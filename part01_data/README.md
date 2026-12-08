# 01 The data — Wang Guangchao — PPT slides 3–6

This section integrates the job-posting tables, cleans skill labels, and constructs the binary and TF-IDF features used throughout the project.
Start with the three commands in the [project README](../README.md); the complete CPU analysis takes approximately 16 minutes.

## Code

| File | Purpose |
|---|---|
| [prepare.py](prepare.py) | Join the supplied tables, inspect missingness and duplicate descriptions, and prepare initial features. |
| [standardize.py](standardize.py) | Normalize skills, apply the minimum-frequency threshold, and create the matrices and title-rule labels. |
| [audit_core.py](../scripts/audit_core.py) | Independently recompute the numerical evidence for slides 3–6 and shared checks for slides 9 and 11. |

Use the common entry point to rebuild inputs in a separate working directory; do not run these preparation scripts against the supplied inputs with overwrite options.

## Included results

No execution is needed to inspect [outputs/submission/01_data/core/core_evidence.json](../outputs/submission/01_data/core/core_evidence.json).
The [slide ledger](../outputs/submission/slide_ledger.csv) maps the numerical claims to their published evidence.

Additional descriptions and figures are included in the [cleaning report](../outputs/data_cleaning_report.md), [feature report](../outputs/feature_preparation_report.md), [EDA report](../outputs/eda_report.md), [quality-control report](../outputs/part02_quality_control.md), and [figures folder](../outputs/figures/).

## Inputs and interpretation

The [raw tables](../data/raw/) contain 12,217 postings joined by `job_link`; the [prepared data](../data/processed/) include 719 selected skill columns.
Skill-frequency percentages use all postings unless otherwise stated, and repeated-description statistics distinguish postings from description groups.
The five job categories are rule-based title proxies rather than human-validated occupational labels.
One-sentence qualifications are listed in the [project README](../README.md), with full numerical details in the [evidence report](../docs/cleanup_report.md).
