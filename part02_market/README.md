# 02 The market — Ma Xiwen — PPT slides 8–11

This section studies skill clusters, association rules, skill networks, classification, and unusual postings.
Use the three commands in the [project README](../README.md) to run the complete CPU analysis from the extracted ZIP.

## Code

| File | Purpose |
|---|---|
| [run_all.py](run_all.py) | Execute input checks, clustering, association rules, networks, classification, and outlier analysis, followed by independent checks. |
| [run.py](run.py) | Implement the six market-analysis stages. |
| [audit.py](audit.py) | Independently verify 1,780 technical checks. |
| [clustering_deduplicated.py](clustering_deduplicated.py) | Assess clustering after removing zero vectors and keeping one posting per description group. |
| [audit_core.py](../scripts/audit_core.py) | Recompute shared numerical evidence for slides 9 and 11. |

## Slides and included results

Every link below points to completed results included in the ZIP.

| Slide | Published evidence |
|---|---|
| 8: Clustering | [02_market/clustering/k_summary.csv](../outputs/submission/02_market/clustering/k_summary.csv), [duplicate diagnostics](../outputs/submission/02_market/clustering/cluster_duplicate_diagnostics.csv), [deduplicated summary](../outputs/submission/02_market/deduplicated/deduplicated_kmeans_summary.csv) |
| 9: Rules and network | [Association results](../outputs/submission/02_market/association/), [all subgroup rules](../outputs/submission/02_market/association/subgroup_rules.csv), [network summary](../outputs/submission/02_market/network/network_summary.json), [network figure](../outputs/submission/02_market/network/skill_network.png) |
| 10: Classification | [Test metrics](../outputs/submission/02_market/classification/test_metrics.csv), [classification summary](../outputs/submission/02_market/classification/classification_summary.json), [grouped split](../outputs/submission/02_market/classification/split_manifest.csv) |
| 11: Outliers | [LOF summary](../outputs/submission/02_market/outliers/lof_summary.json), [example cases](../outputs/submission/02_market/outliers/lof_top30_cases.csv) |
| 9 and 11: Shared checks | [01_data/core/core_evidence.json](../outputs/submission/01_data/core/core_evidence.json) |

## Interpretation

Clustering uses 12,069 nonzero postings for the full analysis and 9,548 postings after description deduplication.
Classification uses grouped splitting to prevent duplicate templates crossing the train/test boundary, and fits the vocabulary and IDF within training folds.
PageRank uses the complete graph of positive skill co-occurrences; the figure shows the top 30 PageRank skills, with only edges occurring in at least 200 postings and colors indicating Louvain groups.
LOF measures unusual local density and does not automatically identify bad data or validate occupations.
Known slide wording and denominator differences are summarized in the [project README](../README.md) and detailed in the [evidence report](../docs/cleanup_report.md).
