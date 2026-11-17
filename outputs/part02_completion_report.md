# Part 02 completion report

## 1. Original data overview

Verified original sources: job_postings 12,217 x 15; job_skills 12,217 x 2; job_summary 12,217 x 2. All job_link sets match. Existing integrated_jobs is 12,217 x 17; cleaned_jobs is 12,217 x 28. Five skill fields and one location remain missing. Repeated descriptions (3,277 rows in 721 groups) and 13 repeated numeric LinkedIn IDs (26 rows) remain flagged, not deleted.

## 2. Audit and requirement checklist

| requirement | before | after | evidence |
| --- | --- | --- | --- |
| Integration, source preservation, missingness and duplicate audit | COMPLETED | COMPLETED | Verified original hashes, dimensions and source-key completeness; reused |
| A. Rule-based normalization, canonical map and similarity candidates | PARTIALLY COMPLETED | COMPLETED | Original whitespace/casefold baseline extended; ambiguous candidates remain review-only |
| B. Non-skill detection, review log and conservative exclusions | NOT COMPLETED | COMPLETED | Occurrence-level review log; narrow exact exclusions only |
| C. At least 50 DISTINCT jobs per canonical skill | NOT COMPLETED | COMPLETED | Recalculated after aliases and exclusions |
| D. Sparse job-by-skill binary matrix with row/column maps | NOT COMPLETED | COMPLETED | All jobs retained; missing-source masks provided |
| E. Full-dataset descriptive TF-IDF matrix | NOT COMPLETED | COMPLETED | Smoothed IDF and L2 normalization; not a supervised pre-fit |
| F. Five heuristic job categories plus ambiguous/unclassified | NOT COMPLETED | COMPLETED | Transparent regex rules; no tie-breaking assignment |
| G1. Top skill frequency EDA | COMPLETED | COMPLETED | Original chart reused; additional canonical-skill chart supplied |
| G2. Long-tail skill frequency EDA | NOT COMPLETED | COMPLETED | New log-log rank-frequency plot |
| G3. Number of distinct skills per job EDA | COMPLETED | COMPLETED | Verified and reused 10_skill_count.png; no duplicate chart |
| G4. Five job category distribution EDA | NOT COMPLETED | COMPLETED | New plot includes ambiguous and unclassified jobs |
| G5. Country distribution EDA | COMPLETED | COMPLETED | Reused 03_search_country.png; query-country caveat retained |
| Reproducibility and final validation | PARTIALLY COMPLETED | COMPLETED | Original pipeline kept; additional script and manifest cover new artifacts |

COMPLETED denotes the requested baseline deliverable and its validations. Human adjudication of flagged candidates remains pending by design; this is not a claim that every token or label has been semantically validated. The original script, manifest, five CSVs, ten figures and reports were checked before processing and are preserved byte-for-byte.

## 3. Skill normalization

| source | canonical | source_jobs | canonical_jobs_after_union_before_exclusion | reason |
| --- | --- | --- | --- | --- |
| powerbi | power bi | 375 | 1403 | User-specified product-name spacing variant |
| nlp | natural language processing | 282 | 604 | User-specified abbreviation expansion |
| communication skills | communication | 1708 | 4175 | User-specified generic skills suffix variant |

The canonical map covers 64,957 baseline labels with full original-variant JSON and explicit reasons. 1,077 character-similarity pairs are review-only; none were applied. See [normalization review](skill_normalization_review.md) for all matching parameters and caveats.

## 4. Non-skill detection and filtering

| canonical_skill | rule_id | occurrences | jobs |
| --- | --- | --- | --- |
| 401(k) match | EXACT_BENEFIT | 13 | 13 |
| 401(k) matching | EXACT_BENEFIT | 9 | 9 |
| 401(k) with company match | EXACT_BENEFIT | 5 | 5 |
| 401(k) with employer match | EXACT_BENEFIT | 4 | 4 |
| 401k match | EXACT_BENEFIT | 5 | 5 |
| 401k matching | EXACT_BENEFIT | 2 | 2 |
| 401k with company match | EXACT_BENEFIT | 11 | 11 |
| company paid holidays | EXACT_BENEFIT | 4 | 4 |
| dental insurance | EXACT_BENEFIT | 81 | 81 |
| employee discounts | EXACT_BENEFIT | 10 | 10 |
| paid holidays | EXACT_BENEFIT | 63 | 63 |
| paid parental leave | EXACT_BENEFIT | 34 | 34 |
| paid time off | EXACT_BENEFIT | 114 | 114 |
| paid time off (pto) | EXACT_BENEFIT | 8 | 8 |
| paid timeoff | EXACT_BENEFIT | 5 | 5 |
| paid vacation | EXACT_BENEFIT | 18 | 18 |
| tuition reimbursement | EXACT_BENEFIT | 80 | 80 |
| vision insurance | EXACT_BENEFIT | 73 | 73 |

Excluded 539 token occurrences (539 distinct job-skill pairs) using narrow exact rules. Retained 9,136 suspicious occurrences for review. The occurrence-level skill_exclusion_log includes BOTH actions; only action=exclude was removed from the derived transactions. All original data remain intact. Full token provenance reconciles.

## 5. Data reduction

| metric | value |
| --- | --- |
| baseline_skill_names | 64957 |
| canonical_names_before_exclusion | 64954 |
| canonical_names_after_exclusion | 64936 |
| selected_skills | 719 |
| below_threshold_skills_not_selected | 64217 |
| threshold_distinct_jobs | 50 |

Selection uses distinct job_link counts AFTER canonicalization and exclusions. Duplicate mentions and aliases within a job count once. Low-frequency labels remain in cleaned transactions; no job is dropped. The retained count is calculated, not assumed from a previous trial.

## 6. Binary matrix

CSR uint8 matrix: 12,217 rows x 719 columns; 165,396 ones; density 1.8829%. Row order follows cleaned_jobs; column order is descending distinct-job count then lexical skill. Row/column maps give explicit zero-based indices. Each canonical job-skill pair is unique. 1 means the skill is listed after the baseline rules; 0 means not observed among selected skills, not proof of lack of ability. Five missing-source jobs are retained as zero rows WITH skills_missing=True and nullable counts in the row map.

## 7. TF-IDF matrix

Implementation: sklearn.feature_extraction.text.TfidfTransformer(norm='l2', use_idf=True, smooth_idf=True, sublinear_tf=False). Input is the binary matrix, so tf is 0/1. idf(s) = ln((1 + N)/(1 + df(s))) + 1, with N = all 12,217 rows including the five flagged unknown rows. Multiply binary values by IDF, then normalize each nonzero row to Euclidean norm 1; zero rows remain zero. IDF is saved in the column map. Dimensions equal the binary matrix. Independent formula reconstruction and serialized reload passed.

IDF gives relatively distinctive skills more weight than ubiquitous ones, but rare/noisy terms are not automatically informative. This is a full-dataset DESCRIPTIVE/UNSUPERVISED representation. Do not use this fitted vocabulary, >=50 filter, or IDF as a supervised train/test preprocessing fit; reselect/refit on training data only. No Part 03 model, clustering, association-rule mining or curriculum matching has been run.

## 8. Five heuristic job categories

| category | jobs | percent_all_jobs |
| --- | --- | --- |
| Data Analyst | 1883 | 15.4129 |
| Data Scientist | 798 | 6.5319 |
| Data Engineer | 1715 | 14.0378 |
| ML Engineer | 818 | 6.6956 |
| Data Architect | 368 | 3.0122 |
| Ambiguous | 39 | 0.3192 |
| Unclassified | 6596 | 53.9903 |

See [category label report](job_category_label_report.md) for exact regex rules, evaluation order, reasons and ambiguous/unclassified examples. Every original job_title is preserved. Labels are heuristics, not ground truth; the same title keywords must not serve as predictors for labels they define.

## 9. EDA

Existing top-skills, country and distinct-skills-per-job figures were reused. New figures cover the canonical long tail, canonical top 20 and all five job categories plus unresolved statuses. [EDA addendum](eda_report_addendum.md) contains charts, actual findings and denominator definitions. The original eda_report.md remains unchanged to preserve the verified package.

## 10. Limitations and review items

Character candidates are not approved synonyms. Retained review-only requirements/benefits may enter the >=50 vocabulary and need domain adjudication; matrix construction is a documented baseline. Comma extraction can fragment compound phrases. Title rules leave ambiguous/unclassified jobs; they are retained. Missing skill rows require an explicit analysis policy. Group train/test splits using both summary identity and numeric LinkedIn IDs; inspect near-duplicates. Search-country bias, January 2024 coverage and extreme work-arrangement imbalance remain. Curriculum data were not supplied, so curriculum coverage is outside this preparation step.

## 11. Reproducibility and validation

Run `.\.venv\Scripts\python.exe -B scripts\complete_part02.py` from the project root. Requires the original verified files, unchanged hashes, Python 3.12.7 and existing packages. No installation is needed. Default behavior refuses existing new targets; inspect them before explicitly using --overwrite-new. That option affects ONLY this script's named new outputs, never prepare_part02.py, part02_manifest.json, raw files or verified earlier outputs. Rules and thresholds are embedded in the script. All new hashes, schemas, versions, source hashes, counts and validation results are in part02_completion_manifest.json. The manifest does not hash itself (to avoid a circular checksum).

| check | passed |
| --- | --- |
| csv_roundtrip_skill_normalization_map | True |
| csv_roundtrip_skill_similarity_candidates | True |
| csv_roundtrip_skill_exclusion_log | True |
| csv_roundtrip_cleaned_skill_transactions | True |
| csv_roundtrip_selected_skill_frequency | True |
| csv_roundtrip_job_skill_matrix_rows | True |
| csv_roundtrip_job_skill_matrix_columns | True |
| csv_roundtrip_job_category_labels | True |
| sparse_roundtrip_job_skill_binary_matrix | True |
| sparse_roundtrip_job_skill_tfidf_matrix | True |
| original_hashes_unchanged | True |
| original_script_and_manifest_unchanged | True |
| all_original_outputs_unchanged | True |
| canonical_map_covers_all_labels | True |
| token_provenance_fully_accounted | True |
| missing_skill_flags_preserved | True |
| threshold_uses_distinct_jobs | True |
| unique_canonical_transactions | True |
| all_job_rows_preserved | True |
| sparse_binary_values_only | True |
| sparse_coordinates_match_transactions | True |
| independent_tfidf_formula | True |
| category_counts_reconcile | True |
| ambiguous_categories_not_forced | True |
| new_pngs_readable | True |

## Exact new artifact paths

- `C:\Users\92936\Desktop\DM\dm project\scripts\complete_part02.py`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\skill_normalization_map.csv`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\skill_similarity_candidates.csv`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\skill_exclusion_log.csv`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\cleaned_skill_transactions.csv`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\selected_skill_frequency.csv`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\job_skill_matrix_rows.csv`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\job_skill_matrix_columns.csv`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\job_category_labels.csv`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\job_skill_binary_matrix.npz`
- `C:\Users\92936\Desktop\DM\dm project\data\processed\job_skill_tfidf_matrix.npz`
- `C:\Users\92936\Desktop\DM\dm project\outputs\figures\11_canonical_skill_long_tail.png`
- `C:\Users\92936\Desktop\DM\dm project\outputs\figures\12_job_category_distribution.png`
- `C:\Users\92936\Desktop\DM\dm project\outputs\figures\13_top_selected_canonical_skills.png`
- `C:\Users\92936\Desktop\DM\dm project\outputs\skill_normalization_review.md`
- `C:\Users\92936\Desktop\DM\dm project\outputs\job_category_label_report.md`
- `C:\Users\92936\Desktop\DM\dm project\outputs\eda_report_addendum.md`
- `C:\Users\92936\Desktop\DM\dm project\outputs\part02_completion_report.md`
- `C:\Users\92936\Desktop\DM\dm project\outputs\part02_completion_manifest.json`
