# Part 02 - Exploratory data analysis

Population: all 12,217 supplied postings. Descriptive snapshot, not a random sample of the job market. All rows are retained; skill and summary repetition can affect prevalence. Date coverage is January 2024, not current market data. No predictive or clustering algorithms were run.

## 1. Job Type

![01_job_type](figures/01_job_type.png)

Onsite: 12,188 (99.76%); Remote: 18; Hybrid: 11. The rare classes are too small for reliable unqualified comparisons; classification would be severely imbalanced.

## 2. Job Level

![02_job_level](figures/02_job_level.png)

Mid senior accounts for 10,919 jobs (89.38%). Only two level labels occur; validate their provenance before using them as targets.

## 3. Search Country

![03_search_country](figures/03_search_country.png)

United States accounts for 10,291 jobs (84.24%). search_country is search metadata, not a verified job-location country.

## 4. Top Locations

![04_top_locations](figures/04_top_locations.png)

There are 2,049 distinct non-missing location strings. The most frequent is New York, NY (280 jobs); one location is missing. Cities, regions, and country-level strings may be mixed.

## 5. Top20 Skills

![05_top20_skills](figures/05_top20_skills.png)

The leading skills are python: 4,755 jobs (38.92%); sql: 4,520 jobs (37.00%); data analysis: 3,227 jobs (26.41%); machine learning: 2,632 jobs (21.54%); communication: 2,489 jobs (20.37%). Each job counts at most once per normalized skill; denominator includes all jobs, including five with unknown skills.

## 6. Skill Comparison Country

![06_skill_comparison_country](figures/06_skill_comparison_country.png)

For python, observed prevalence ranges from 32.7% to 46.5% across search countries. Rates use all postings within each country, not total skill tokens. These descriptive differences may reflect search terms, employers, missingness, and repeated templates; they are not population estimates or significance tests.

## 7. Top Job Titles

![07_top_job_titles](figures/07_top_job_titles.png)

There are 6,484 distinct original titles. Senior Data Engineer is most frequent (285, 2.33%); titles show a long tail. Search-position labels should not be substituted for actual titles.

## 8. Summary Length

![08_summary_length](figures/08_summary_length.png)

Summary length median: 3,991 characters; mean: 4,275.8; range: 21-19,197. 5 summaries have fewer than 100 characters and need review. Length measures include whitespace; no summaries were truncated in the CSVs.

## 9. Missing Values

![09_missing_values](figures/09_missing_values.png)

Only job_skills (5, 0.0409%) and job_location (1, 0.0082%) are missing. No imputation or row deletion was used. Whitespace-only strings are audited separately.

## 10. Skill Count

![10_skill_count](figures/10_skill_count.png)

Among 12,212 jobs with observed skill fields, median distinct skill count is 23, mean 25.57, range 1-218. Five unknown counts remain missing rather than zero; long lists may reflect extraction artifacts.

## Cross-cutting limitations

3,277 postings belong to repeated-summary groups, which can inflate apparent independent support. Additionally, 13 numeric LinkedIn job IDs occur across 26 unique URL rows; one such ID group has different descriptions. Country distributions reflect query metadata and search coverage. Skill normalization does not resolve synonyms, compound phrases, or extraction errors. Review exact and near duplicates before split design, and use training-only transformations for Part 03.
