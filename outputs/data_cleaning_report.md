# Part 02 - Data integration and cleaning

## Scope and preservation

Read all three raw files using Python 3.12.7 and pandas 3.1.1. No raw file or original text field was changed; no job rows were removed. Integrated data: 12,217 rows x 17 columns. Cleaned data: 12,217 rows x 28 columns, including all original columns and derived fields.

Empty CSV fields are missing. Literal strings such as NA/NULL are preserved using keep_default_na=False. Whitespace is audited separately. CSV exports represent missing values as empty fields and Boolean values as True/False; CSV does not retain pandas dtypes.

## Integration validation

Both joins used how='left', validate='one_to_one', and indicators. Key sets were compared before merging, including right-only checks. Indicators were verified then removed to retain exactly 17 columns.

| joined_table | both | left_only | right_only |
| --- | --- | --- | --- |
| job_skills | 12217 | 0 | 0 |
| job_summary | 12217 | 0 | 0 |

## Missing-value distribution

| column | missing | percent |
| --- | --- | --- |
| job_link | 0 | 0.0 |
| last_processed_time | 0 | 0.0 |
| last_status | 0 | 0.0 |
| got_summary | 0 | 0.0 |
| got_ner | 0 | 0.0 |
| is_being_worked | 0 | 0.0 |
| job_title | 0 | 0.0 |
| company | 0 | 0.0 |
| job_location | 1 | 0.0082 |
| first_seen | 0 | 0.0 |
| search_city | 0 | 0.0 |
| search_country | 0 | 0.0 |
| search_position | 0 | 0.0 |
| job_level | 0 | 0.0 |
| job_type | 0 | 0.0 |
| job_skills | 5 | 0.0409 |
| job_summary | 0 | 0.0 |

### By search_country

| search_country | jobs | missing_skills | missing_location | missing_skills_percent |
| --- | --- | --- | --- | --- |
| Australia | 301 | 0 | 0 | 0.0 |
| Canada | 630 | 0 | 0 | 0.0 |
| United Kingdom | 995 | 1 | 0 | 0.1005 |
| United States | 10291 | 4 | 1 | 0.0389 |

### By job_type

| job_type | jobs | missing_skills | missing_location | missing_skills_percent |
| --- | --- | --- | --- | --- |
| Hybrid | 11 | 0 | 0 | 0.0 |
| Onsite | 12188 | 5 | 1 | 0.041 |
| Remote | 18 | 0 | 0 | 0.0 |

### By job_level

| job_level | jobs | missing_skills | missing_location | missing_skills_percent |
| --- | --- | --- | --- | --- |
| Associate | 1298 | 1 | 0 | 0.077 |
| Mid senior | 10919 | 4 | 1 | 0.0366 |

## Dates and Boolean flags

| source | derived | parse_failures | minimum | maximum |
| --- | --- | --- | --- | --- |
| last_processed_time | last_processed_at_utc | 0 | 2024-01-19 09:45:09.215838+00:00 | 2024-01-21 17:37:07.790936+00:00 |
| first_seen | first_seen_date | 0 | 2024-01-12 00:00:00 | 2024-01-17 00:00:00 |

Original date strings remain intact. first_seen_date is a date-only datetime with no inferred timezone; last_processed_at_utc is parsed to UTC, retaining fractional seconds. Invalid non-missing dates cause the script to stop. Derived got_summary_bool, got_ner_bool, and is_being_worked_bool use the explicit t=True/f=False mapping with nullable Boolean dtype; unknown flags cause a failure.

The four constant status columns remain in cleaned_jobs.csv: last_status, got_summary, got_ner, and is_being_worked. They are omitted from the feature table. Five missing skill fields remain despite got_ner=t; the flag is not proof of usable skill content.

## Repeated summaries

| unique_texts | repeated_groups | jobs_in_repeated_groups | excess_occurrences | groups_with_multiple_companies | groups_with_multiple_titles | groups_with_multiple_locations |
| --- | --- | --- | --- | --- | --- | --- |
| 9661 | 721 | 3277 | 2556 | 85 | 87 | 501 |

Exact text repetition may represent shared templates, repostings, multi-location advertisements, or duplicated extraction. Multiple titles/locations/companies within groups support caution, but these data alone cannot identify the cause. Different job links are not automatically independent observations. No repeated summaries were deleted. summary_group_id is SHA-256 of the unmodified UTF-8 text; summary_group_size is audit metadata.

Largest repeated-text groups (text withheld here to keep the report compact):

| jobs | companies | titles | locations | example_company | example_title |
| --- | --- | --- | --- | --- | --- |
| 136 | 1 | 1 | 128 | Recruiting from Scratch | Senior MLOps Engineer |
| 101 | 1 | 1 | 95 | Recruiting from Scratch | Staff Machine Learning Engineer, Series A |
| 53 | 1 | 1 | 52 | Recruiting from Scratch | Senior Machine Learning Engineer - AI |
| 53 | 1 | 1 | 53 | Recruiting from Scratch | Senior Data Engineer, Public Company |
| 51 | 10 | 3 | 44 | Univisioncommunicationsinc | Customer Service Representative/Data Analyst/Data Entry Clerk |
| 45 | 1 | 1 | 44 | Recruiting from Scratch | Senior MLS Engineer, Autonomous Driving Startup |
| 40 | 1 | 40 | 40 | DeRisk Technologies | Data Center Engineer - Las Vegas |
| 39 | 1 | 1 | 39 | Jobs for Humanity | Senior Data Engineer |
| 37 | 1 | 2 | 26 | Agoda | Lead Data Engineer (Fintech team) (Bangkok based, relocation provided) |
| 34 | 1 | 1 | 34 | Deloitte | Contractor - Epic Clarity Data Analyst - Revenue Cycle |

## Unusual values and checks

| check | count |
| --- | --- |
| unexpected_link_format | 0 |
| unparsed_link_job_id | 0 |
| duplicate_numeric_job_id_excess | 13 |
| repeated_numeric_job_id_groups | 13 |
| rows_with_repeated_numeric_job_ids | 26 |
| processed_before_first_seen | 0 |
| summaries_under_100_chars | 5 |
| unexpected_job_type | 0 |
| unexpected_job_level | 0 |

| column | whitespace_only | outer_whitespace |
| --- | --- | --- |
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
| job_skills | 0 | 0 |
| job_summary | 0 | 0 |

### URL hosts and repeated LinkedIn job IDs

| host | jobs |
| --- | --- |
| www.linkedin.com | 10277 |
| uk.linkedin.com | 995 |
| ca.linkedin.com | 632 |
| au.linkedin.com | 301 |
| mx.linkedin.com | 10 |
| in.linkedin.com | 1 |
| it.linkedin.com | 1 |

Regional *.linkedin.com hosts are accepted LinkedIn URL forms, not invalid URLs or proof of a posting's country. The derived linkedin_job_id extracts the terminal numeric identifier and retains it as a string. Exact job_link remains the validated integration key. Distinct URL slugs can refer to the same numeric job ID; the following groups require entity-level review before deduplication or train/test splitting.

| linkedin_job_id | rows | summaries | companies | titles | locations |
| --- | --- | --- | --- | --- | --- |
| 3620841953 | 2 | 1 | 1 | 2 | 1 |
| 3620846078 | 2 | 1 | 1 | 2 | 1 |
| 3718422091 | 2 | 1 | 1 | 2 | 1 |
| 3782095022 | 2 | 1 | 2 | 1 | 1 |
| 3787077888 | 2 | 1 | 1 | 2 | 1 |
| 3793798767 | 2 | 2 | 1 | 2 | 1 |
| 3796941902 | 2 | 1 | 2 | 1 | 1 |
| 3800588179 | 2 | 1 | 1 | 2 | 1 |
| 3801102678 | 2 | 1 | 1 | 2 | 1 |
| 3801856675 | 2 | 1 | 1 | 2 | 1 |
| 3804637881 | 2 | 1 | 1 | 2 | 1 |
| 3804637882 | 2 | 1 | 1 | 2 | 1 |
| 3804638772 | 2 | 1 | 1 | 2 | 1 |

13 numeric IDs occur in 26 rows; 1 of those ID groups has multiple exact summaries. Therefore grouping solely by summary_group_id would not cover all potential identity leakage. Preserve both identifiers and construct a split policy that keeps rows sharing either numeric job ID or exact summary together. No records were removed or coalesced.

Shortest summaries (review examples, original values retained in CSV):

| job_title | company | chars | job_summary |
| --- | --- | --- | --- |
| Client Database Manager | Design Miami/ | 21 | - Show more Show less |
| Temporary Billing Data Entry Coordinator | Control Point Associates, Inc. | 77 | Data Entry for Billing Department, starting as temporary. Show more Show less |
| Java; Big Data; SRE Engineer | The Dignify Solutions, LLC | 85 | Required Skills Java, Big Data, REST frameworks, API development. Show more Show less |
| Java; Big Data; SRE Engineer | The Dignify Solutions, LLC | 85 | Required Skills Java, Big Data, REST frameworks, API development. Show more Show less |
| Database Engineer | Accroid Inc | 92 | Charlotte, NC - Onsite Skills Databases, Azure, Mongo, Terraform MongoDB Show more Show less |

job_type describes work arrangement, not contract type. Only two job_level labels occur. search_country/search_city/search_position are collection metadata, not verified location or occupation labels. No geographic corrections, URL canonicalization, text rewriting, or arbitrary fills were applied.

## Decisions for Part 03

Retain all rows; address missing skills per task. Use both numeric job identity and exact-summary groups for leakage-aware splits and investigate near-duplicates later. Do not use summary_group_size or collection/status metadata as predictors without a clear justification. The extreme work-arrangement imbalance rules out casual interpretation of accuracy. Review short summaries and long skill tokens before semantic analysis.
