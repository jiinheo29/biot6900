# Beyond Neutralization Breadth: Evaluating Model Robustness in Sequence-Based Developability Prioritization of SARS-CoV-2 Antibodies

**BIOT 6900 · AI-Powered Biotech Workflows · Capstone project**

## Research question

Does reported SARS-CoV-2 neutralization breadth correspond to favorable *predicted* antibody developability, and how stable is candidate prioritization when neutralization annotations or the PSR prediction model change?

This project integrates CoV-AbDab neutralization annotations for five viral variants (WT, Omicron BA.1, BA.2, BA.5, and XBB) with **saved predictions from pretrained DELPHI models**. The two predicted developability endpoints are PSR and SEC PASS scores. The analysis examines breadth–score associations, Pareto-based prioritization, and sensitivity to annotation definitions and PSR model choice.

**Scope:** This repository reproduces data preparation and downstream analyses from archived DELPHI predictions. It does **not** train DELPHI. Fresh DELPHI inference requires the separate DELPHI codebase, compatible environment, and pretrained model checkpoints, which are not supplied here.

## Repository layout

```text
biot6900_capstone/
├── README.md
├── requirements.txt
├── scripts/
│   └── prepare_data.py
├── notebooks/
│   ├── 01_exploratory_analysis.ipynb
│   ├── 02_delphi_predictions.ipynb
│   ├── 03_statistical_analysis.ipynb
│   └── 04_candidate_prioritization.ipynb
├── data/
│   ├── raw/
│   │   └── CoV-AbDab_080224.csv
│   └── processed/
│       ├── antibody_cohort.csv
│       ├── neutralization_matrix.csv
│       ├── delphi_input.csv
│       ├── analysis_dataset.csv
│       ├── delphi_input_pred_psr_filter_onehot_transformer_onehot_ipi_psr_trainset.csv
│       ├── delphi_input_pred_psr_filter_ablang_cnn_ipi_psr_trainset.csv
│       └── delphi_input_pred_sec_filter_onehot_transformer_onehot_ipi_sec_5000.csv
└── results/
    └── figures/
```

Additional processed tables and figures are generated or used by the notebooks. The layout above highlights essential files, rather than listing every intermediate output.

## Setup

Use Python 3.10 or 3.11 and run commands **from the `biot6900_capstone` directory**:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ipykernel install --user --name biot6900-capstone --display-name "Python (BIOT6900 Capstone)"
```

Choose the **Python (BIOT6900 Capstone)** kernel in Jupyter. The notebooks currently define the project path as `Path.home() / "biot6900_capstone"`; place the folder at `~/biot6900_capstone` or update the `PROJECT_ROOT` / `ROOT` variable at the start of each notebook to match its actual location. This is especially important if the project is stored inside an existing GitHub repository.

## Reproduce the analysis

1. **Data preparation:** Ensure `data/raw/CoV-AbDab_080224.csv` is available, then run:

   ```bash
   python scripts/prepare_data.py
   ```

   This regenerates `antibody_cohort.csv`, `neutralization_matrix.csv`, and `delphi_input.csv`. **It overwrites those three files**, so make a backup if you need to compare against archived versions. In the verified local run, this produced 2,992 unique paired-sequence records and passed the script's data-integrity checks. This is a *pre-inference* count, not the final analysis cohort.

2. **Exploratory analysis:** Run `notebooks/01_exploratory_analysis.ipynb`.

3. **Saved prediction outputs:** The three `delphi_input_pred_*.csv` files listed above are the archived predictions used for the one-hot PSR, AbLang-CNN PSR, and SEC comparisons. `notebooks/02_delphi_predictions.ipynb` documents the original DELPHI exploration and inference workflow; **do not use Restart & Run All on notebook 02 as a clean-environment reproduction step**. Some cells invoke an external `~/delphi` repository and checkpoints and can fail or attempt inference. The supplied `analysis_dataset.csv` supports the downstream workflow without rerunning those cells.

4. **Statistical analysis:** Run `notebooks/03_statistical_analysis.ipynb`, using the archived `analysis_dataset.csv` and other included inputs.

5. **Candidate prioritization:** Run `notebooks/04_candidate_prioritization.ipynb`. It recalculates Pareto sets, checks neutralization annotations against the raw table, compares PSR models, and exports tables and figures.

**Important:** The notebooks are not yet fully location-independent or validated in a fresh environment. Their saved outputs document the completed local analysis; successful installation of `requirements.txt` alone does not guarantee that all notebooks will run unchanged from a nested GitHub directory.

## Methods and interpretation

- **Neutralization breadth:** The five-variant panel counts explicitly reported positive neutralization annotations. Missing annotations are not treated as negative. The preparation script requires a recorded positive or negative outcome for each variant and excludes conflicting records for the same variant.
- **WEAK vs STRONG:** A positive annotation explicitly marked `(weak)` is tracked separately. The STRONG-only sensitivity analysis excludes weak-positive evidence when counting strong neutralization. These labels describe source annotations, not harmonized experimental potency measurements.
- **Sequence handling:** The preparation script requires valid paired heavy/light-chain amino-acid sequences and CDRH3, then deduplicates by paired heavy/light sequence. Later analyses apply additional sequence-length eligibility filters.
- **Predicted developability:** PSR and SEC PASS are model predictions, **not experimental developability assays or calibrated clinical success probabilities**. Scores from different PSR models should not be interpreted as directly calibrated against each other.
- **Prioritization:** Pareto frontiers identify non-dominated antibodies for the stated objectives. The global breadth–PSR–SEC frontier and within-subset PSR–SEC frontiers are different analyses.
- **Limitations:** Source studies and assay conditions are heterogeneous, and one source contributes a large majority of annotations. There is no new wet-lab validation. Observed associations do not establish causation or clinical efficacy.

## Representative results

The archived analysis identified 2,964 sequence-eligible antibodies; 325 were reported positive against all five variants, but none of these had five STRONG-only annotations. Seventy-three had STRONG neutralization against at least four variants. The global Pareto frontier included 28 candidates; a separate PSR–SEC frontier within the five-of-five subset included seven. Among the STRONG ≥4 subset, the one-hot and AbLang-based PSR models selected partially overlapping candidate sets (Jaccard overlap 0.30). Refer to the notebooks and report for exact definitions, statistics, and figures.

## Data provenance and redistribution

The source table is `CoV-AbDab_080224.csv` from **CoV-AbDab**, an external antibody database. Cite the original database and the DELPHI model/software according to the project report and upstream documentation. Before publishing the repository publicly, confirm that redistribution of the raw database export and model-derived prediction files is permitted. If the raw CSV is not distributed, obtain the corresponding source export and place it at the path shown above; a different database snapshot may change the results.
