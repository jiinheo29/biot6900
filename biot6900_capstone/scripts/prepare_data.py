#!/usr/bin/env python3
"""Prepare a conservative five-variant SARS-CoV-2 antibody cohort for DELPHI."""
from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw/CoV-AbDab_080224.csv'
OUT = ROOT / 'data/processed'
PANEL = {
    'WT': 'SARS-CoV2_WT',
    'BA1': 'SARS-CoV2_Omicron-BA1',
    'BA2': 'SARS-CoV2_Omicron-BA2',
    'BA5': 'SARS-CoV2_Omicron-BA5',
    'XBB': 'SARS-CoV2_Omicron-XBB',
}
AA = re.compile(r'^[ACDEFGHIKLMNPQRSTVWY]+$')
ANNOTATION = re.compile(r'\s*\([^)]*\)')


def parse_entries(value):
    """Extract panel labels and whether each entry is explicitly marked (weak)."""
    result = {}
    if pd.isna(value):
        return result
    for raw in str(value).split(';'):
        raw = raw.strip()
        label = ANNOTATION.sub('', raw).strip()
        if label not in PANEL.values():
            continue
        weak = bool(re.search(r'\(\s*weak\s*\)', raw, flags=re.I))
        result.setdefault(label, []).append(weak)
    return result


def main():
    if not RAW.exists():
        raise SystemExit(f'Missing input: {RAW}')
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(RAW, low_memory=False)
    print('Raw rows:', len(df))
    for col in ['VHorVHH', 'VL', 'CDRH3']:
        df[col] = df[col].fillna('').astype(str).str.strip().str.upper()
    valid = df['Ab or Nb'].eq('Ab')
    for col in ['VHorVHH', 'VL', 'CDRH3']:
        valid &= df[col].map(lambda x: bool(AA.fullmatch(x)))
    related = pd.Series(False, index=df.index)
    for col in ['Binds to', 'Neutralising Vs', 'Not Neutralising Vs']:
        related |= df[col].fillna('').str.contains('SARS-CoV2', case=False, regex=False)
    df = df.loc[valid & related].copy()
    print('Valid paired SARS-CoV-2 Ab rows:', len(df))

    records = []
    for _, row in df.iterrows():
        pos = parse_entries(row['Neutralising Vs'])
        neg = parse_entries(row['Not Neutralising Vs'])
        if not all(v in pos or v in neg for v in PANEL.values()):
            continue
        if any(v in pos and v in neg for v in PANEL.values()):
            continue
        item = {
            'Name': row['Name'], 'HSEQ': row['VHorVHH'],
            'LSEQ': row['VL'], 'CDR3': row['CDRH3'],
            'Protein + Epitope': row['Protein + Epitope'],
            'Sources': row['Sources'],
        }
        for short, label in PANEL.items():
            item[short] = int(label in pos)
            # Only positive entries marked '(weak)' count as weak-positive.
            # A negative annotation is never treated as positive or weak-positive.
            item[f'{short}_weak'] = int(label in pos and any(pos[label]))
        records.append(item)
    cohort = pd.DataFrame.from_records(records)
    print('Complete, conflict-free panel rows:', len(cohort))
    if cohort.empty:
        raise SystemExit('No records satisfy the panel. Check source labels.')

    # Deduplicate by paired sequence. Discordant outcome patterns are excluded
    # rather than selecting one arbitrary source record.
    cohort['sequence_key'] = cohort['HSEQ'] + '|' + cohort['LSEQ']
    outcomes = list(PANEL)
    discordant = cohort.groupby('sequence_key')[outcomes].nunique().gt(1).any(axis=1)
    bad_keys = set(discordant[discordant].index)
    print('Paired sequences with discordant panel outcomes:', len(bad_keys))
    cohort = cohort.loc[~cohort['sequence_key'].isin(bad_keys)].copy()
    # For identical outcomes, retain weak if any supporting positive record was weak.
    weak_cols = [f'{x}_weak' for x in PANEL]
    weak_max = cohort.groupby('sequence_key')[weak_cols].max()
    # Preserve the first source record for each paired sequence, matching the
    # original preprocessing and downstream antibody-name assignments.
    cohort = cohort.drop_duplicates('sequence_key').copy()
    for col in weak_cols:
        cohort[col] = cohort['sequence_key'].map(weak_max[col])
    cohort = cohort.sort_values(['Name', 'sequence_key']).reset_index(drop=True)
    cohort.insert(0, 'BARCODE', [f'AB{i:05d}' for i in range(1, len(cohort) + 1)])
    cohort['breadth_n'] = cohort[outcomes].sum(axis=1)
    cohort['breadth_fraction'] = cohort['breadth_n'] / len(outcomes)
    cohort['any_weak'] = cohort[weak_cols].max(axis=1)

    # Sanity checks for the exported cohort.
    assert cohort['BARCODE'].is_unique, 'Duplicate BARCODE values'
    assert cohort['sequence_key'].is_unique, 'Duplicate paired sequences'
    assert cohort[outcomes].isin([0, 1]).all().all(), 'Non-binary outcomes'
    assert cohort[weak_cols].isin([0, 1]).all().all(), 'Non-binary weak flags'
    for variant in PANEL:
        assert (cohort[f'{variant}_weak'] <= cohort[variant]).all(), (
            f'Weak-positive flag without positive outcome: {variant}'
        )
    print('Data integrity checks passed.')

    antibody_cols = ['BARCODE', 'Name', 'HSEQ', 'LSEQ', 'CDR3', 'Protein + Epitope', 'Sources']
    cohort[antibody_cols].to_csv(OUT / 'antibody_cohort.csv', index=False)
    matrix_cols = ['BARCODE', 'Name'] + outcomes + weak_cols + ['breadth_n', 'breadth_fraction', 'any_weak']
    cohort[matrix_cols].to_csv(OUT / 'neutralization_matrix.csv', index=False)
    cohort[['BARCODE', 'HSEQ', 'LSEQ', 'CDR3']].to_csv(OUT / 'delphi_input.csv', index=False)
    print('Unique, non-discordant paired sequences:', len(cohort))
    print('Breadth counts:')
    print(cohort['breadth_n'].value_counts().sort_index().to_string())
    for filename in ['antibody_cohort.csv', 'neutralization_matrix.csv', 'delphi_input.csv']:
        print('Saved:', OUT / filename)

if __name__ == '__main__':
    main()
