# Part 02 - Data Audit & Integration: Column Inspection

Python: `3.12.7`; interpreter: `C:\Users\92936\Desktop\DM\dm project\.venv\Scripts\python.exe`; pandas: `3.1.1`.

## Method

All three files were read in full with pandas.read_csv using UTF-8, low_memory=False, and default missing-value detection. Types below are pandas-inferred types, not a predefined schema. Missing percentages use each file's row count. Blank/whitespace-only strings and surrounding whitespace are checked separately. Representative values are deterministic samples from distinct non-null values (first, middle, last where possible), each truncated to at most 80 characters before Markdown escaping. They are illustrative, not frequency-based. Columns with fewer than three distinct non-null values show all available values rather than repeating them. No join, cleaning, or source-file write was performed.

## job_postings

File: `data/raw/job_postings.csv`  
Rows: **12,217**; columns: **15**; fully duplicated rows beyond their first occurrence: **0**.

Column names: `job_link`, `last_processed_time`, `last_status`, `got_summary`, `got_ner`, `is_being_worked`, `job_title`, `company`, `job_location`, `first_seen`, `search_city`, `search_country`, `search_position`, `job_level`, `job_type`.

| Column | Inferred dtype | Non-null | Missing | Missing % | Distinct non-null | Representative values (up to 3) |
|---|---|---:|---:|---:|---:|---|
| job_link | str | 12,217 | 0 | 0.0000% | 12,217 | https://www.linkedin.com/jobs/view/senior-machine-learning-engineer-at-jobs-f...<br>https://www.linkedin.com/jobs/view/remote-buyer-sap-data-entry-at-avani-tech-...<br>https://www.linkedin.com/jobs/view/medical-technologist-mls-or-mlt-at-communi... |
| last_processed_time | str | 12,217 | 0 | 0.0000% | 5,763 | 2024-01-21 08:08:48.031964+00<br>2024-01-21 16:25:58.85471+00<br>2024-01-19 23:26:27.593516+00 |
| last_status | str | 12,217 | 0 | 0.0000% | 1 | Finished NER |
| got_summary | str | 12,217 | 0 | 0.0000% | 1 | t |
| got_ner | str | 12,217 | 0 | 0.0000% | 1 | t |
| is_being_worked | str | 12,217 | 0 | 0.0000% | 1 | f |
| job_title | str | 12,217 | 0 | 0.0000% | 6,484 | Senior Machine Learning Engineer<br>Machine Learning Engineer, Prescient Design<br>Medical Technologist, MLS or MLT |
| company | str | 12,217 | 0 | 0.0000% | 3,947 | Jobs for Humanity<br>Gwinnett County Government<br>CompSource Mutual Insurance Company |
| job_location | str | 12,216 | 1 | 0.0082% | 2,049 | New Haven, CT<br>Greater Orlando<br>Kalispell, MT |
| first_seen | str | 12,217 | 0 | 0.0000% | 6 | 2024-01-14<br>2024-01-15<br>2024-01-17 |
| search_city | str | 12,217 | 0 | 0.0000% | 801 | East Haven<br>Barre<br>Lake Wales |
| search_country | str | 12,217 | 0 | 0.0000% | 4 | United States<br>Canada<br>Australia |
| search_position | str | 12,217 | 0 | 0.0000% | 711 | Agricultural-Research Engineer<br>Aeronautical-Design Engineer<br>Tourist-Information Assistant |
| job_level | str | 12,217 | 0 | 0.0000% | 2 | Mid senior<br>Associate |
| job_type | str | 12,217 | 0 | 0.0000% | 3 | Onsite<br>Hybrid<br>Remote |

Observed single-column key candidates (unique and non-null): `job_link`. Uniqueness alone does not establish semantic suitability or future stability.

| Text column | Whitespace-only non-null values | Values with surrounding whitespace |
|---|---:|---:|
| job_link | 0 | 0 |
| last_processed_time | 0 | 0 |
| last_status | 0 | 0 |
| got_summary | 0 | 0 |
| got_ner | 0 | 0 |
| is_being_worked | 0 | 0 |
| job_title | 0 | 0 |
| company | 0 | 0 |
| job_location | 0 | 0 |
| first_seen | 0 | 0 |
| search_city | 0 | 0 |
| search_country | 0 | 0 |
| search_position | 0 | 0 |
| job_level | 0 | 0 |
| job_type | 0 | 0 |

## job_skills

File: `data/raw/job_skills.csv`  
Rows: **12,217**; columns: **2**; fully duplicated rows beyond their first occurrence: **0**.

Column names: `job_link`, `job_skills`.

| Column | Inferred dtype | Non-null | Missing | Missing % | Distinct non-null | Representative values (up to 3) |
|---|---|---:|---:|---:|---:|---|
| job_link | str | 12,217 | 0 | 0.0000% | 12,217 | https://www.linkedin.com/jobs/view/senior-machine-learning-engineer-at-jobs-f...<br>https://www.linkedin.com/jobs/view/remote-buyer-sap-data-entry-at-avani-tech-...<br>https://www.linkedin.com/jobs/view/medical-technologist-mls-or-mlt-at-communi... |
| job_skills | str | 12,212 | 5 | 0.0409% | 12,204 | Machine Learning, Programming, Python, Scala, Java, Data Engineering, Distrib...<br>Data analysis, Business analytics, Consulting, HR data, External reporting, R...<br>Medical Technology, MLS, Microbiology, Clinical Pathology, Laboratory Equipme... |

Observed single-column key candidates (unique and non-null): `job_link`. Uniqueness alone does not establish semantic suitability or future stability.

| Text column | Whitespace-only non-null values | Values with surrounding whitespace |
|---|---:|---:|
| job_link | 0 | 0 |
| job_skills | 0 | 0 |

## job_summary

File: `data/raw/job_summary.csv`  
Rows: **12,217**; columns: **2**; fully duplicated rows beyond their first occurrence: **0**.

Column names: `job_link`, `job_summary`.

| Column | Inferred dtype | Non-null | Missing | Missing % | Distinct non-null | Representative values (up to 3) |
|---|---|---:|---:|---:|---:|---|
| job_link | str | 12,217 | 0 | 0.0000% | 12,217 | https://www.linkedin.com/jobs/view/senior-machine-learning-engineer-at-jobs-f...<br>https://www.linkedin.com/jobs/view/remote-buyer-sap-data-entry-at-avani-tech-...<br>https://www.linkedin.com/jobs/view/medical-technologist-mls-or-mlt-at-communi... |
| job_summary | str | 12,217 | 0 | 0.0000% | 9,661 | Company Description Jobs for Humanity is partnering with Capital One to build...<br>About Valence Labs Valence Labs is a research and productization engine withi...<br>Job Description Weekend night shift position Fri, Sat and Sun 6P-630A Medical... |

Observed single-column key candidates (unique and non-null): `job_link`. Uniqueness alone does not establish semantic suitability or future stability.

| Text column | Whitespace-only non-null values | Values with surrounding whitespace |
|---|---:|---:|
| job_link | 0 | 0 |
| job_summary | 0 | 0 |

## Common columns

Across all three datasets: `job_link`.

- job_postings / job_skills: `job_link`
- job_postings / job_summary: `job_link`
- job_skills / job_summary: `job_link`

## job_link joining-key audit

Duplicate excess = non-null occurrences beyond the first per key. Duplicate groups = distinct keys appearing more than once. Rows in duplicate groups include every occurrence. Missing keys are excluded from these duplicate counts and set comparisons.

| Dataset | Present | Non-null | Missing | Distinct non-null | Duplicate excess | Duplicate groups | Rows in duplicate groups |
|---|---|---:|---:|---:|---:|---:|---:|
| job_postings | Yes | 12,217 | 0 | 12,217 | 0 | 0 | 0 |
| job_skills | Yes | 12,217 | 0 | 12,217 | 0 | 0 | 0 |
| job_summary | Yes | 12,217 | 0 | 12,217 | 0 | 0 | 0 |

### Exact cross-file key coverage

Comparisons below use the original parsed key strings with no trimming, case folding, or URL normalization.

| A | B | Shared distinct keys | A only | B only | A keys covered by B | B keys covered by A |
|---|---|---:|---:|---:|---:|---:|
| job_postings | job_skills | 12,217 | 0 | 0 | 100.0000% | 100.0000% |
| job_postings | job_summary | 12,217 | 0 | 0 | 100.0000% | 100.0000% |
| job_skills | job_summary | 12,217 | 0 | 0 | 100.0000% | 100.0000% |


Distinct keys shared by all three datasets: **12,217**.

## Interpretation and integration recommendations

- `job_link` exists in all files and is the natural joining-key candidate. It is complete and unique in every file, supporting a one-to-one join for these snapshots.
- Exact key sets match across all three files; no unmatched records are expected when joining these snapshots on job_link.
- Use job_postings as the base table if the unit of analysis is a job posting. Before a later merge, enforce the observed cardinality with pandas merge validation and inspect an indicator column. No merge was executed here.
- Review column-level missingness, text whitespace, duplicate rows, and inferred numeric/date types before feature engineering. A text field being non-null does not prove its contents are valid.
- Any date/time-looking columns remain at their inferred type; validate formats and time zones separately. Multi-valued skill text may require tokenization and vocabulary standardization in a later approved step.
- URL keys should be checked for semantic duplicates (different URL spellings for the same job) and stability over time. Exact-string uniqueness does not rule those out.

## Important findings for further investigation

- Important analytical fields are job_title, company, job_location, search_city, search_country, search_position, job_level, job_type, job_skills, and job_summary. Distinguish search metadata from the actual posting attributes.
- job_location has 1 missing value (0.0082%); job_skills has 5 (0.0409%). All other columns have zero missing values under the stated parsing rules.
- Every column is inferred as pandas str. last_processed_time and first_seen need date/time validation before chronological analysis; got_summary, got_ner, and is_being_worked contain string flags rather than Boolean values.
- Four processing columns are constant: last_status = Finished NER, got_summary = t, got_ner = t, and is_being_worked = f. They provide no variation for modeling in this snapshot. got_ner = t does not imply that job_skills is non-missing: five skill fields are missing.
- job_summary has 9,661 distinct texts across 12,217 non-null rows: 2,556 occurrences repeat an earlier exact text under different unique job_link values. These are repeated descriptions, not fully duplicated rows. Investigate repostings or shared templates before treating them as independent observations or splitting training/test data.
- job_skills has 12,204 distinct texts among 12,212 non-null entries: 8 occurrences repeat an earlier exact skill string. Shared skill lists may be legitimate.
- job_type values are Onsite, Hybrid, and Remote, so this field describes work arrangement rather than full-time/part-time employment. job_level has only Associate and Mid senior; assess whether this limited classification suits the project question.
- No whitespace-only non-null values or surrounding-whitespace values were found in any text column. No fully duplicated rows were found in any file.

## Source integrity

| Source | SHA-256 before | SHA-256 after | Unchanged |
|---|---|---|---|
| job_postings.csv | 11146785a447cb571d0082b14d4151db7b8d2fe7369a8968fe1bb8500803bc3c | 11146785a447cb571d0082b14d4151db7b8d2fe7369a8968fe1bb8500803bc3c | Yes |
| job_skills.csv | 916c1eb6a807ba8e2b48590c7089493e21586edf17e60b4326a1af017ac99b49 | 916c1eb6a807ba8e2b48590c7089493e21586edf17e60b4326a1af017ac99b49 | Yes |
| job_summary.csv | 7527ef82064aa355370a8820dc6d08b94881df1531f32be1e7c0a5096f925ba0 | 7527ef82064aa355370a8820dc6d08b94881df1531f32be1e7c0a5096f925ba0 | Yes |
