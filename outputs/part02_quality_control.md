# Part 02 - Quality control

All automated checks passed.

| file | rows | columns | readback |
| --- | --- | --- | --- |
| data\processed\integrated_jobs.csv | 12217 | 17 | PASS (all values and missing masks) |
| data\processed\cleaned_jobs.csv | 12217 | 28 | PASS (all values and missing masks) |
| data\processed\job_skills_long.csv | 314950 | 4 | PASS (all values and missing masks) |
| data\processed\skill_frequency.csv | 64957 | 6 | PASS (all values and missing masks) |
| data\processed\modeling_features.csv | 12217 | 21 | PASS (all values and missing masks) |

- Integrated shape is exactly 12,217 x 17. Both source-key comparisons and merge indicators match fully.
- All 12,217 job keys remain unique in integrated, cleaned, and modeling tables.
- Every original field matches its source after integration, and original fields remain unchanged in cleaned data.
- All five CSVs reopen with identical values, missing masks, shape, and column order; datetime columns are checked after parsing.
- Long-table token positions are unique per job; repeated skills are deliberately retained as occurrences. Frequency aggregates reconcile to distinct job-skill pairs and all occurrences.
- All 10 PNGs exist and decode successfully.
- Source SHA-256 hashes match before/after processing and the earlier column-inspection report.
- No raw files, packages, Git state, or notebooks were changed by this script.

## Original file integrity

| file | sha256 | unchanged |
| --- | --- | --- |
| job_postings.csv | 11146785a447cb571d0082b14d4151db7b8d2fe7369a8968fe1bb8500803bc3c | Yes |
| job_skills.csv | 916c1eb6a807ba8e2b48590c7089493e21586edf17e60b4326a1af017ac99b49 | Yes |
| job_summary.csv | 7527ef82064aa355370a8820dc6d08b94881df1531f32be1e7c0a5096f925ba0 | Yes |

## Remaining concerns

Preserved missing values: five skills and one location. Repeated-summary groups: 721; jobs in these groups: 3,277. Repeated numeric LinkedIn IDs: 13, covering 26 rows, including one ID group with different exact summaries. Summary texts under 100 characters: 5. Comma splitting may over-split compound skill phrases; no fuzzy corrections were applied. Extreme work-arrangement imbalance, search-driven sampling, and 2024 snapshot coverage limit generalization.

## Readiness

Ready for Part 03 task design and leakage-aware splitting. Modeling features are intentionally unencoded and preserve missingness; choose target, split/group policy, handling of missing skills, categorical encoders, and training-only text transformations before fitting algorithms. This is not a claim that a final estimator matrix or validated target already exists.
