# 03 The fit — Li Ziyi — PPT slides 12–17 and 20

This section compares market skill demand with course coverage and student self-assessments using extractive-centroid clustering, optimal transport, and preregistered survey analysis.
Use the three commands in the [project README](../README.md) for the complete CPU analysis; the ZIP contains the required inputs and real Qwen embeddings.

## Slides, code, and included results

| Slides | Implementation | Published evidence |
|---|---|---|
| 12: k-NLPmeans | [Algorithm](knlpmeans/algorithm.py), [paired experiment](knlpmeans/paired.py), [CPU cache verification](knlpmeans/cached.py), [fixed protocol](knlpmeans/input_form_protocol.json) | [03_fit/knlpmeans/seed_verification.csv](../outputs/submission/03_fit/knlpmeans/seed_verification.csv), [comparison summary](../outputs/submission/03_fit/knlpmeans/cached_results.json) |
| 13: Course and skill structure | [OT analysis](ot_alignment/analysis.py), [slide experiments](ot_alignment/slide_analysis.py) | [Alignment summary](../outputs/submission/03_fit/ot/alignment_summary.csv), [skill-group distances](../outputs/submission/03_fit/ot/group_distance_matrix.csv), [course supply](../outputs/submission/03_fit/ot/supply_by_group.csv) |
| 14 and 20: Uncertainty and random curricula | [Slide experiments](ot_alignment/slide_analysis.py) | [Bootstrap intervals](../outputs/submission/03_fit/ot/bootstrap_intervals.csv), [random-curriculum comparisons](../outputs/submission/03_fit/ot/random_curricula.csv), [complete OT results](../outputs/submission/03_fit/ot/) |
| 15: Survey | [Survey analysis](survey/run.py), [preregistration](../docs/survey_prediction_preregistration.md), [dated registration record](../docs/preregistration_record.txt), [deviations](../docs/survey_deviations.md) | [Survey results](../outputs/submission/03_fit/survey/survey_results.json), [quality flags](../outputs/submission/03_fit/survey/quality_flags.csv), [market mapping](../outputs/submission/03_fit/survey/market_12_literal_mapping.csv), [permutation and bootstrap draws](../outputs/submission/03_fit/survey/) |
| 16: Coverage and mismatch | [OT analysis](ot_alignment/analysis.py) | [Alignment summary](../outputs/submission/03_fit/ot/alignment_summary.csv), [supply metadata](../outputs/submission/03_fit/ot/metadata.json) |
| 17: Course simulation | [Slide experiments](ot_alignment/slide_analysis.py) | [Best courses](../outputs/submission/03_fit/ot/course_best.csv), [baseline candidates](../outputs/submission/03_fit/ot/course_candidates_baseline.csv), [Spark-required candidates](../outputs/submission/03_fit/ot/course_candidates_spark_required.csv), [impacts](../outputs/submission/03_fit/ot/course_impacts.csv), [sensitivity](../outputs/submission/03_fit/ot/spark_sensitivity.csv) |

## Inputs and scope

The [curriculum mapping](../data/curriculum/) documents 43 courses and 27 skill groups, including the evidence for each mapping.
The [anonymous survey CSV](../inputs/survey_first36.csv) contains 36 responses, with 18 in the main sample; the original identifiable workbook is not required.
The [Qwen cache](../cache/qwen/) contains real embeddings and paired results for five seeds and 9,548 deduplicated postings.
The CPU path verifies these cached results without downloading a model or repeating encoding and fitting, and fitting-time increases remain measurements from the original GPU run.

OT uses 9,656 deduplicated postings and a common PPMI/SVD skill geometry; this denominator differs from the clustering denominator.
The course simulation evaluates all 2,925 combinations of three skill groups, while the uncertainty analysis includes 2,000 random curricula and 300 bootstrap draws per job category.
Survey tests use 10,000 permutations with seed 42 and report the issued questionnaire's deviations from the preregistration.
Known differences from the slides are summarized in the [project README](../README.md), with full details in the [evidence report](../docs/cleanup_report.md).
