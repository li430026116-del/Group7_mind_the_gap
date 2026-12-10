# Mind the GAP! STAT 4073 Data Mining Group Project 

| Team member | PPT section and code folder |
|---|---|
| Wang Guangchao | 01 The data, slides 3–6: [part01_data/](part01_data/README.md) |
| Ma Xiwen | 02 The market, slides 8–11: [part02_market/](part02_market/README.md) |
| Li Ziyi | 03 The fit, slides 12–17 and 20: [part03_fit/](part03_fit/README.md) |

We analyze skills in 12,217 LinkedIn job postings and compare market demand with the BNBU Data Science curriculum and 36 anonymous student responses.

Extract the ZIP, open a terminal in the extracted project folder, and use Python 3.11 (tested with 3.11.9); on Windows PowerShell, run:

```powershell
python -m venv .venv-reproduce
.venv-reproduce/Scripts/python.exe -m pip install -r requirements.txt -c requirements-lock.txt
.venv-reproduce/Scripts/python.exe scripts/reproduce.py
```

The CPU analysis takes approximately **16 minutes**, excluding dependency installation; [outputs/submission/](outputs/submission/) already contains the completed results, so every slide and report number can be checked without running the analysis.

## Folder overview

| Folder | Contents |
|---|---|
| `part01_data/` | The data. Integration, cleaning and skill-name standardization |
| `part02_market/` | The market. Clustering, association rules, skill networks, classification and outlier detection |
| `part03_fit/` | The fit. Optimal transport in `ot_alignment/`, k-NLPmeans in `knlpmeans/` and the student survey in `survey/` |
| `scripts/` | Pipeline entry point (`reproduce.py`) and cross-section checks |
| `data/` | Raw postings, prepared tables and the curriculum mapping |
| `inputs/` | Anonymous survey responses (first 36) |
| `cache/qwen/` | Qwen embeddings for offline CPU verification |
| `outputs/submission/` | Completed results, organized by section. All report and slide numbers come from here |
| `outputs/` (other files) | Data-preparation reports and figures for The data |
| `report_figures/` | Scripts that draw Figures 1 to 11 of the written report |
| `docs/` | Slide number checklist, evidence report, survey preregistration and verification records |
| `tests/` | Automated tests |

## Running the analysis

The extracted ZIP is self-contained and includes the source code, data, anonymous survey input, Qwen embedding cache, and completed results.

- On macOS/Linux, replace `.venv-reproduce/Scripts/python.exe` with `.venv-reproduce/bin/python` in the commands above.
- Installing dependencies requires package access; the CPU analysis then runs offline without a GPU, model download, or Hugging Face account.
- Allow at least 8 GB of RAM and additional disk space for the environment and intermediate files.
- Keep `scikit-learn==1.8.0` because the grouped train/test split depends on its implementation.
- Run commands from the extracted project folder, and keep the supplied data and cache folders together.

New outputs and logs are written to `outputs/reproduction/`; the supplied results in [outputs/submission/](outputs/submission/) remain available for comparison.
For a second complete run, append `--output outputs/reproduction_fresh`; to continue an interrupted run, append `--resume` and use the same output directory.
The progress labels `part02` and `part03` refer to **The data** and **The market**, respectively; the remaining labels refer to shared checks or **The fit**.

The entry point copies preparation inputs into a separate working directory before rebuilding and checking them; use this entry point rather than running preparation scripts with overwrite options.
The Qwen step verifies supplied embeddings and recomputes clustering comparisons; it does not repeat encoding or fitting, and fitting-time increases are measurements from the original GPU experiment.

Optional offline tests:

```powershell
.venv-reproduce/Scripts/python.exe -m pytest -q
```

The supplied execution completed all eight analysis/report stages, 1,780 market-analysis checks, and 40 tests; the tests took approximately 42 seconds.

## Slides, code, and completed results

All result links below point to files included in `outputs/submission/`.
The [slide ledger](outputs/submission/slide_ledger.csv) lists all 111 numerical claims, with full precision and `published_source` paths; qualifications are detailed in the [evidence report](docs/cleanup_report.md).

| Slides | Implementation | Included results |
|---|---|---|
| 3–6: The data | [Preparation](part01_data/prepare.py), [standardization](part01_data/standardize.py), [independent checks](scripts/audit_core.py) | [01_data/core/core_evidence.json](outputs/submission/01_data/core/core_evidence.json) |
| 8: Clustering | [Market analysis](part02_market/run.py), [deduplicated analysis](part02_market/clustering_deduplicated.py) | [02_market/clustering/k_summary.csv](outputs/submission/02_market/clustering/k_summary.csv), [duplicate diagnostics](outputs/submission/02_market/clustering/cluster_duplicate_diagnostics.csv), [deduplicated summary](outputs/submission/02_market/deduplicated/deduplicated_kmeans_summary.csv) |
| 9: Rules and networks | [Market analysis](part02_market/run.py), [independent checks](scripts/audit_core.py) | [02_market/association/](outputs/submission/02_market/association/), [network summary](outputs/submission/02_market/network/network_summary.json), [network figure](outputs/submission/02_market/network/skill_network.png), [shared core evidence](outputs/submission/01_data/core/core_evidence.json) |
| 10: Classification | [Market analysis](part02_market/run.py) | [02_market/classification/test_metrics.csv](outputs/submission/02_market/classification/test_metrics.csv), [classification summary](outputs/submission/02_market/classification/classification_summary.json), [split manifest](outputs/submission/02_market/classification/split_manifest.csv) |
| 11: Outliers | [Market analysis](part02_market/run.py), [independent checks](scripts/audit_core.py) | [02_market/outliers/lof_summary.json](outputs/submission/02_market/outliers/lof_summary.json), [example cases](outputs/submission/02_market/outliers/lof_top30_cases.csv), [shared core evidence](outputs/submission/01_data/core/core_evidence.json) |
| 12: k-NLPmeans | [Paired experiment](part03_fit/knlpmeans/paired.py), [CPU cache verification](part03_fit/knlpmeans/cached.py) | [03_fit/knlpmeans/seed_verification.csv](outputs/submission/03_fit/knlpmeans/seed_verification.csv), [cached comparison](outputs/submission/03_fit/knlpmeans/cached_results.json) |
| 13: Curriculum and skill distances | [OT analysis](part03_fit/ot_alignment/analysis.py), [slide experiments](part03_fit/ot_alignment/slide_analysis.py) | [03_fit/ot/alignment_summary.csv](outputs/submission/03_fit/ot/alignment_summary.csv), [skill-group distances](outputs/submission/03_fit/ot/group_distance_matrix.csv), [course supply](outputs/submission/03_fit/ot/supply_by_group.csv), [metadata](outputs/submission/03_fit/ot/metadata.json) |
| 14 and 20: Uncertainty and random curricula | [Slide experiments](part03_fit/ot_alignment/slide_analysis.py) | [03_fit/ot/bootstrap_intervals.csv](outputs/submission/03_fit/ot/bootstrap_intervals.csv), [bootstrap draws](outputs/submission/03_fit/ot/bootstrap_draws.csv), [random-curriculum summary](outputs/submission/03_fit/ot/random_curricula.csv), [random draws](outputs/submission/03_fit/ot/random_curricula_draws.csv) |
| 15: Student survey | [Survey analysis](part03_fit/survey/run.py); [preregistration](docs/survey_prediction_preregistration.md), [dated registration record](docs/preregistration_record.txt), [deviations](docs/survey_deviations.md) | [03_fit/survey/survey_results.json](outputs/submission/03_fit/survey/survey_results.json), [quality flags](outputs/submission/03_fit/survey/quality_flags.csv), [market mapping](outputs/submission/03_fit/survey/market_12_literal_mapping.csv), [permutation and bootstrap results](outputs/submission/03_fit/survey/) |
| 16: Coverage and mismatch | [OT analysis](part03_fit/ot_alignment/analysis.py), [slide experiments](part03_fit/ot_alignment/slide_analysis.py) | [03_fit/ot/alignment_summary.csv](outputs/submission/03_fit/ot/alignment_summary.csv), [metadata](outputs/submission/03_fit/ot/metadata.json) |
| 17: Course simulation | [Slide experiments](part03_fit/ot_alignment/slide_analysis.py) | [03_fit/ot/course_best.csv](outputs/submission/03_fit/ot/course_best.csv), [baseline candidates](outputs/submission/03_fit/ot/course_candidates_baseline.csv), [Spark-required candidates](outputs/submission/03_fit/ot/course_candidates_spark_required.csv), [course impacts](outputs/submission/03_fit/ot/course_impacts.csv), [Spark sensitivity](outputs/submission/03_fit/ot/spark_sensitivity.csv) |

Slides 7, 18, and 19 have no separate quantitative claims in the numerical checklist.
The completed [execution record](outputs/submission/execution.json) gives commands and measured durations; the [environment listing](outputs/submission/environment.txt) gives package versions.

## Included inputs and methods

| Input | Purpose |
|---|---|
| [data/raw/](data/raw/) | Supplied Kaggle job postings, skills, and descriptions, joined by `job_link`. |
| [data/processed/](data/processed/) | Prepared job tables, skill transactions, labels, and 12,217 × 719 binary/TF-IDF matrices. |
| [data/curriculum/](data/curriculum/) | Manually documented mapping of 43 BNBU courses to 27 skill groups, including cell-level evidence. |
| [inputs/survey_first36.csv](inputs/survey_first36.csv) | The first 36 survey responses with identifiers and source details removed. |
| [cache/qwen/](cache/qwen/) | Real Qwen embeddings and paired-experiment results for offline CPU verification. |

**The data** covers integration, cleaning, skill normalization, frequency filtering, and binary/TF-IDF representations.
**The market** covers K-means, hierarchical clustering, association rules, PageRank/HITS/Louvain, KNN, Multinomial Naive Bayes, decision trees, and Local Outlier Factor.
**The fit** covers extractive-summary centroids, PPMI/SVD skill geometry, balanced optimal transport, 2,000 random curricula, 300 bootstrap draws per job category, all 2,925 three-group course combinations, and preregistered survey permutation tests.

Classification uses job-title rules as proxy labels, with duplicate groups kept together during splitting and vocabulary/IDF fitted within training folds.
Survey analyses describe associations, not evidence that courses cause individual ability; course coverage measures demand mentions rather than employability.

## Known differences from the slides

Each item below is documented in the [evidence report](docs/cleanup_report.md).

- The 84% US figure describes the search-country field, not verified job locations.
- The 539 and 9,136 values count label occurrences, while the 27% duplicate figure includes the first posting of each repeated-description group.
- The 6,635 postings without one category include 6,596 unmatched and 39 ambiguously matched titles.
- The clustering silhouette is 0.0319 for 12,069 nonzero postings and 0.0264 for 9,548 deduplicated postings, whereas OT uses 9,656 deduplicated postings.
- The network's 200-job threshold filters displayed edges, while PageRank uses every positive co-occurrence edge.
- The outlier example represents 53 postings sharing one description, not 53 description groups.
- k-NLPmeans uses extractive summaries, and its CPU verification reuses real embeddings rather than repeating model fitting.
- Survey Q3 asks respondents to guess common market skills, and the literal recruitment mapping ranks deep learning 11th of 12 rather than last.
- The issued survey lacks one preregistered attention item, so the main sample of 18 uses the available quality flags.
- Fixed-seed simulations give 83.7% rather than 85% for random skill profiles and 95.15% rather than 96% for ML Engineer's random-curriculum comparison.
- With foundational supply included, no job category exceeds a 50% random-curriculum win rate, which does not mean every win rate is zero.
- Making Spark required swaps the Data Analyst/ML Engineer ordering while retaining the broader distance pattern and the Data Engineer elective paradox.

## References

1. Kaggle, *Data Science Job Postings & Skills (2024)*, by asaniczka; the supplied CSV files are the data used in this project. https://www.kaggle.com/datasets/asaniczka/data-science-job-postings-and-skills
2. Diaz-Rodriguez, J. (2026), *Summaries as centroids for interpretable and scalable text clustering*, ICLR 2026, arXiv:2502.09667; our implementation uses extractive summaries.
3. Flamary, R., et al. (2021), *POT: Python Optimal Transport*, JMLR 22(78), 1–8.
4. Qwen Team, *Qwen3-Embedding-0.6B*, model revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`.
5. BNBU, *Four-Year Study Plan of Data Science Programme, 2026 cohort*; the supplied curriculum mapping records the evidence used.
6. Pedregosa, F., et al. (2011), *Scikit-learn: Machine Learning in Python*, JMLR 12, 2825–2830.
