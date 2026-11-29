# STAT4073 Part 03: Skill mining experiments

This folder contains the analysis, checks, report generator, and result-viewing notebooks for Part 03. The scripts use the existing Part 02 inputs in this repository.

## Run from the repository root

Use Python 3.12 in an isolated virtual environment:

```bash
python -m venv .venv-part03
# Windows PowerShell: .venv-part03\Scripts\Activate.ps1
# macOS/Linux: source .venv-part03/bin/activate
python -m pip install -r part03/requirements.txt
python part03/run_all.py --output-root part03/results
```

The script refuses to replace a completed stage. Use a new output directory for a new experiment. It reads local data only and requires no GitHub login, API key, or model download. Estimated runtime on the execution machine: clustering ~19 s; association ~131 s; other stages several seconds each. Times depend on hardware and installed versions; do not treat them as universal complexity benchmarks.

Run individual stages, in this order:

```bash
python part03/run_part03.py --stage input --output-root part03/results
python part03/run_part03.py --stage clustering --output-root part03/results
python part03/run_part03.py --stage association --output-root part03/results
python part03/run_part03.py --stage network --output-root part03/results
python part03/run_part03.py --stage classification --output-root part03/results
python part03/run_part03.py --stage outliers --output-root part03/results
python part03/audit_part03.py --output-root part03/results
```

`audit_part03.py` verifies the archived k=8 / seed=17 interpretation, so it deliberately stops if a different solution is obtained. It also checks byte-level protected-input hashes. On another checkout, different line endings can trigger that check: investigate and document differences; do not silently disable it. The self-contained input copies match the recorded hashes.

## Files and dependencies

| Location | Purpose |
| --- | --- |
| `run_part03.py` | Input, clustering, association, network, classification, outlier implementations |
| `run_all.py` | Runs the six stages sequentially and executes the independent recount audit |
| `audit_part03.py` | Recounts metrics, verifies grouping and protected inputs |
| `review_cases.py` | Selects traceable rule, classification and LOF cases from the archived results |
| `build_report.py` | Rebuilds the concise PDF/Markdown report from archived result tables |
| `notebooks/` | Five lightweight module notebooks to inspect saved results; no duplicated modelling implementation |
| `results/input/` | Reconstructed TF-IDF, input audit, configuration and all-row eligibility map |
| `results/clustering/` | 25 runs, seed stability, all assignments, centroids, profiles and sample comparator |
| `results/association/` | Full bounded itemsets/rules, subgroup contrasts and algorithm timings |
| `results/network/` | All graph edges, centrality scores, Louvain groups and bridge evidence |
| `results/classification/` | CV folds, train vocabulary, full split, predictions, errors and confusion matrices |
| `results/outliers/` | All scores with 148 unscored mappings, top 30 cases |
| `results/audit/` | Acceptance checks, case reviews, result hashes and holdout concentration |
| `results/network_initial_hierarchical/` | Archived diagnostic only; not the final bridge analysis |
| `provenance/` | Source snapshots corresponding to executed stages |

To regenerate the PDF, install `requirements-report.txt`, then run `python part03/review_cases.py` followed by `python part03/build_report.py`. These rebuild only derived report/case files for the archived results. The five notebooks read the generated outputs under `part03/results/`. Open them with Jupyter after the run completes. Generated results, reports, and caches are excluded from Git. The optional `python part03/refresh_network_figure.py` regenerates the network figure from the saved network results.

## Interpretation policy

- TF-IDF was reconstructed as `normalize(binary * saved_idf)` with `idf = log((1+n)/(1+df))+1`. The original repository TF-IDF NPZ was not downloadable through the connector; **its bytes were not verified**. Every selected binary entry was independently reproduced from raw skills.
- Clustering uses ordinary Euclidean-objective K-means on normalized TF-IDF, not spherical K-means. Cosine silhouette is a separate evaluation metric. DB uses Euclidean distance.
- Zero vectors remain mapped to the original jobs, with missing-source and no-selected-skill statuses separated.
- Association uses the fixed 719-term baseline; maximum itemset length 3, support >=2%, confidence >=60%, lift >=1.2. Subgroups additionally require at least 20 joint occurrences. Counts are postings, not deduplicated independent employers or unique demands. Full rule files are archives; use selected cases in the report for presentation.
- The network uses complete weighted co-occurrence, int64 counts, PageRank alpha=.85, and HITS. Weighted Louvain (resolution=1, seed=4073) is the small supplementary method explicitly listed in the outline; it is not claimed as lecture-taught. A four-group hierarchical diagnostic produced a 687-skill residual group and was unsuitable for bridge interpretation; its results are preserved separately.
- Classification targets are title-rule proxies. Only five single-match categories are eligible. Titles, summaries, employers and URLs are never predictors. Identical summaries and numeric LinkedIn IDs form connected groups before splitting. Vocabularies (>=50 jobs) and IDF are fit only on the training partition of each fold. The selected model is chosen by inner CV, not by held-out results.
- LOF is exploratory and does not determine automatic removal. The sklearn fixed-20-neighbor implementation can handle ties differently from Lecture11's tie-inclusive neighborhood definition. No outlier accuracy is claimed.
- The original skill vocabulary still contains known non-skill terms and unresolved aliases. No semantic freeze, validated occupational labels, curriculum coverage, causal effect, market trend or representative-market estimate is claimed.
- Part04 embeddings, advanced classifiers, SOTA/LLM methods and curriculum coverage are outside this Part03 delivery. This does **not** mean the entire course project satisfies its advanced-method requirement.
- AI assisted implementation, execution and verification. The outline's other-team-member review and any institutional AI disclosure are for the group to complete; they have not been fabricated.
