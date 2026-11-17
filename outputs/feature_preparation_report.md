# Part 02 - Feature preparation

## Skill parsing and preservation

1. Preserve the entire original job_skills field in integrated_jobs.csv and cleaned_jobs.csv.
2. For non-missing fields only, split on literal commas as requested.
3. Preserve each original substring, including surrounding whitespace, in skill_original; retain its one-based skill_position.
4. Derive skill by collapsing whitespace, stripping outer whitespace, and Unicode casefolding. Keep punctuation, abbreviations, and word order. No fuzzy matching, stemming, synonyms, or spelling repairs.
5. Exclude only empty normalized tokens from the long table. Keep repeated non-empty tokens as occurrences. Missing source fields generate no invented skill rows.
6. Count distinct jobs per normalized skill for prevalence; separately count all token occurrences. Denominators are explicit.

| measure | value |
| --- | --- |
| token_rows | 314950 |
| distinct_normalized_skills | 64957 |
| jobs_with_skills | 12212 |
| jobs_with_valid_tokens | 12212 |
| empty_tokens_excluded | 0 |
| repeated_normalized_tokens_within_job | 2704 |
| normalized_skills_with_multiple_original_variants | 9910 |
| max_token_characters | 315 |
| tokens_over_100_characters | 331 |
| fields_with_semicolons | 5 |
| fields_with_newlines | 0 |
| fields_with_commas_inside_parentheses | 1 |

Comma splitting is a mechanical extraction assumption. A comma embedded in a skill phrase can over-split it. Semicolons and slashes are retained, not treated as extra separators; long descriptive tokens may not be atomic skills. Capitalization can sometimes encode meaning, so original tokens remain available for reversals. All variant counts include original whitespace differences.

Longest normalized tokens for review:

| skill | characters | skill_original |
| --- | --- | --- |
| performs changes according to process teamwork and best practices for it change management i.e. d... | 315 |  Performs changes according to process teamwork and best practices for IT Change Management i.e. ... |
| eligibility for access to sensitive compartment information (sci) in accordance with intelligence... | 296 |  Eligibility for Access to Sensitive Compartment Information (SCI) in Accordance with Intelligenc... |
| aws technologies and services (rds aws backup s3 athena kinesis glue lambda cloudwatch cloudforma... | 271 |  AWS Technologies and Services (RDS AWS Backup S3 Athena Kinesis Glue Lambda CloudWatch CloudForm... |
| advanced ability to partner with customers it managers developers database administrators systems... | 268 |  Advanced ability to partner with customers IT managers developers database administrators system... |
| 2 years of experience analyzing data related to fdii beat gilti planning r&d credits meals & ente... | 257 |  2 years of experience analyzing data related to FDII BEAT GILTI Planning R&D Credits Meals & Ent... |

## Output contracts

- job_skills_long.csv: 314,950 token-occurrence rows; job_link, skill, skill_original, skill_position. job_link is intentionally repeated. (job_link, skill_position) uniquely identifies a retained token; (job_link, skill) may repeat. Join original job_skills from cleaned_jobs with many_to_one validation when needed.
- skill_frequency.csv: 64,957 normalized skills; job_count (distinct jobs), occurrence_count (including repetition), original_variant_count, percent_all_jobs (denominator 12,217), percent_jobs_with_skills (denominator 12,212).
- modeling_features.csv: 12,217 job rows and 21 columns. It is an unencoded, task-neutral feature table, not an immediately numeric estimator matrix.

## Feature transformations

| column | dtype_in_memory | missing | role |
| --- | --- | --- | --- |
| job_link | string | 0 | identifier / join only |
| linkedin_job_id | string | 0 | numeric URL identifier stored as text; identity/split metadata, not predictor |
| summary_group_id | string | 0 | group-aware split metadata; not predictor |
| summary_group_size | Int64 | 0 | audit only; not predictor (full-snapshot frequency) |
| first_seen_date | datetime64[us] | 0 | temporal split metadata; evaluate before predictor use |
| job_title_normalized | string | 0 | candidate categorical input; potential target must be excluded from X |
| company_normalized | string | 0 | candidate categorical input; potential target must be excluded from X |
| job_location_normalized | string | 1 | candidate categorical input; potential target must be excluded from X |
| search_city_normalized | string | 0 | search metadata; optional categorical covariate with provenance caveat |
| search_country_normalized | string | 0 | search metadata; optional categorical covariate with provenance caveat |
| search_position_normalized | string | 0 | search metadata; optional categorical covariate with provenance caveat |
| job_level_normalized | string | 0 | candidate categorical input; potential target must be excluded from X |
| job_type_normalized | string | 0 | candidate categorical input; potential target must be excluded from X |
| skill_count | Int64 | 5 | candidate numeric input; missingness preserved |
| skill_token_count | Int64 | 5 | candidate numeric input; missingness preserved |
| summary_char_count | Int64 | 0 | candidate numeric input; missingness preserved |
| summary_word_count | Int64 | 0 | candidate numeric input; missingness preserved |
| title_char_count | Int64 | 0 | candidate numeric input; missingness preserved |
| job_skills_missing | boolean | 0 | missingness indicator; check for constant values in chosen subset |
| job_location_missing | boolean | 0 | missingness indicator; check for constant values in chosen subset |
| job_summary_missing | boolean | 0 | missingness indicator; check for constant values in chosen subset |

Categorical *_normalized fields apply only whitespace collapse/strip/casefold; original labels remain in cleaned_jobs. skill_count counts distinct normalized skills; skill_token_count counts retained occurrences. Both remain missing for the five unknown source fields. Summary/title character counts use original strings including whitespace. summary_word_count counts Unicode regex \b\w+\b tokens, an approximate length measure rather than linguistic tokenization. Missing flags come from original fields. No imputation, scaling, one-hot encoding, TF-IDF, feature selection, or model fitting has been performed.

## Top skills

| skill | job_count | occurrence_count | original_variant_count | percent_all_jobs | percent_jobs_with_skills |
| --- | --- | --- | --- | --- | --- |
| python | 4755 | 4810 | 5 | 38.921175 | 38.937111 |
| sql | 4520 | 4610 | 3 | 36.997626 | 37.012774 |
| data analysis | 3227 | 3293 | 6 | 26.414013 | 26.424828 |
| machine learning | 2632 | 2684 | 5 | 21.543751 | 21.552571 |
| communication | 2489 | 2506 | 3 | 20.37325 | 20.381592 |
| data visualization | 2267 | 2330 | 6 | 18.55611 | 18.563708 |
| project management | 1715 | 1737 | 5 | 14.037816 | 14.043564 |
| aws | 1714 | 1740 | 2 | 14.029631 | 14.035375 |
| communication skills | 1708 | 1712 | 4 | 13.980519 | 13.986243 |
| data engineering | 1698 | 1714 | 6 | 13.898666 | 13.904356 |
| tableau | 1671 | 1705 | 3 | 13.677662 | 13.683262 |
| data science | 1656 | 1691 | 5 | 13.554883 | 13.560432 |
| r | 1528 | 1544 | 3 | 12.507162 | 12.512283 |
| data modeling | 1498 | 1520 | 5 | 12.261603 | 12.266623 |
| data management | 1457 | 1470 | 5 | 11.926005 | 11.930888 |
| java | 1418 | 1434 | 4 | 11.606777 | 11.61153 |
| problem solving | 1395 | 1410 | 5 | 11.418515 | 11.42319 |
| data analytics | 1381 | 1402 | 6 | 11.303921 | 11.308549 |
| data warehousing | 1377 | 1408 | 5 | 11.27118 | 11.275794 |
| spark | 1371 | 1395 | 3 | 11.222068 | 11.226662 |

## Handoff to Part 03

Choose a research task and target first. Exclude identifiers, grouping metadata, target-derived inputs, and unsuitable collection metadata from predictors. Keep records connected by either summary_group_id or linkedin_job_id in the same split; summary groups alone miss one repeated-ID group with different descriptions. Assess broader reposting and company leakage. Split before fitting imputers, encoders, scalers, or text vocabularies; skill_frequency.csv is descriptive full-data EDA, not a training-derived vocabulary. High-cardinality title/company/location fields need a task-specific encoding plan. No missing skill field should silently become an all-zero skill vector without an unknown-data policy. For association analysis, derive transactions from distinct (job_link, skill) pairs and document missing exclusions. No Part 03 algorithms were run.

## Reproduction and reload

Run from the project root: `.\.venv\Scripts\python.exe -B scripts\prepare_part02.py`. A rerun refuses to overwrite existing target artifacts by default. Inspect them first and explicitly add `--overwrite` to regenerate only the listed Part 02 outputs. Raw data is never a target.

Reload CSVs with dtype='string', keep_default_na=False, then map empty fields to pd.NA. Parse first_seen_date with pandas.to_datetime; parse last_processed_at_utc with utc=True and format='mixed'. Map True/False strings to nullable Boolean; convert count/position columns to nullable Int64 and percentages to numeric. The manifest records dtypes, dimensions, checksums, and package versions. Preserve the manifest and this script alongside the outputs.
