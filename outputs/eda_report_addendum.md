# Part 02 EDA addendum - canonical skills and job categories

The original eda_report.md and ten PNGs are preserved. Existing country distribution, baseline top skills and distinct-skill-count plots were verified and reused; these remain explicitly baseline rather than post-canonicalization statistics.

## Reused charts

![Baseline skills per job](figures/10_skill_count.png)

![Search country distribution](figures/03_search_country.png)

The original skill-count chart counts distinct whitespace/casefold-normalized skills per observed job, excludes the five missing source fields, and satisfies the requested distinct-skills-per-job EDA. Its baseline median is 23; it is not relabeled as a cleaned count. Search country is query metadata, not verified job geography.

## Long-tail canonical frequency

![Long-tail canonical frequency](figures/11_canonical_skill_long_tail.png)

After aliasing and narrow exclusions there are 64,936 canonical labels. 46,174 (71.11%) appear in only one job. The >=50-distinct-job threshold retains 719 skills and leaves 64,217 out of the matrix vocabulary; these labels remain in cleaned_skill_transactions.csv. Both axes use log scales; counts are distinct jobs.

## Canonical top skills

![Canonical top skills](figures/13_top_selected_canonical_skills.png)

| canonical_skill | distinct_job_count | percent_all_jobs | minimum_distinct_jobs |
| --- | --- | --- | --- |
| python | 4755 | 38.921175 | 50 |
| sql | 4520 | 36.997626 | 50 |
| communication | 4175 | 34.173692 | 50 |
| data analysis | 3227 | 26.414013 | 50 |
| machine learning | 2632 | 21.543751 | 50 |
| data visualization | 2267 | 18.55611 | 50 |
| project management | 1715 | 14.037816 | 50 |
| aws | 1714 | 14.029631 | 50 |
| data engineering | 1698 | 13.898666 | 50 |
| tableau | 1671 | 13.677662 | 50 |

Percentages use all postings, including five with unknown skills. Alias union counts prevent double counting; no claim of verified semantic demand is made for retained review-only labels.

## Job categories

![Job categories](figures/12_job_category_distribution.png)

| category | jobs | percent_all_jobs |
| --- | --- | --- |
| Data Analyst | 1883 | 15.4129 |
| Data Scientist | 798 | 6.5319 |
| Data Engineer | 1715 | 14.0378 |
| ML Engineer | 818 | 6.6956 |
| Data Architect | 368 | 3.0122 |
| Ambiguous | 39 | 0.3192 |
| Unclassified | 6596 | 53.9903 |

Ambiguous and unclassified statuses are shown explicitly rather than removed from the denominator. These categories describe title-rule matches, not work arrangements or verified ground truth.

## Representation coverage

The sparse matrix has 148 all-zero rows: 5 have unknown source skills and 143 have observed source data but no selected retained skill. Consult skills_missing in the row map; zero cannot be interpreted as absence of skills for unknown records. The snapshot is from January 2024 and contains repeated descriptions and numeric job IDs; prevalence is descriptive of this collection.
