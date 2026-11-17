# Skill normalization and non-skill review

## Preserved baseline

The verified job_skills_long.csv remains unchanged. Each mapping row retains ALL exact original token variants as JSON, the baseline normalized label, canonical label, method, rule ID and reason. Original token occurrences remain traceable by (job_link, skill_position). Canonical transaction rows aggregate those occurrences without losing their original names or positions.

## Applied rules

| source | canonical | source_jobs | canonical_jobs_after_union_before_exclusion | reason |
| --- | --- | --- | --- | --- |
| powerbi | power bi | 375 | 1403 | User-specified product-name spacing variant |
| nlp | natural language processing | 282 | 604 | User-specified abbreviation expansion |
| communication skills | communication | 1708 | 4175 | User-specified generic skills suffix variant |

Only these three user-supplied equivalences are applied. No fuzzy decision changes the canonical map. Identity rows preserve every other baseline term. Counts after aliasing are DISTINCT job unions, not sums that double-count a job mentioning both aliases.

## Character-similarity review

Generated 1,077 unique review pairs in skill_similarity_candidates.csv. For candidate retrieval only, remove whitespace; retain punctuation. Eligible labels have 5-60 characters after whitespace removal. Anchors occur in at least 50 distinct jobs. Retrieve by character trigrams with Jaccard >=0.30 and length ratio >=0.70; inspect the top 5 anchors per source, then require SequenceMatcher ratio >=0.90 and retain at most 3 per source. Ties are lexical. Existing explicit alias equivalents are omitted. No candidate is applied. This bounded search is not exhaustive and omits rare/rare pairs and short abbreviations. Character likeness does not establish semantic equivalence.

| skill_a | skill_b | a_distinct_jobs | b_distinct_jobs | character_similarity | trigram_jaccard | review_status | mapping_applied | reason |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| air flow | airflow | 1 | 413 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| angular js | angularjs | 51 | 15 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| azure data bricks | azure databricks | 20 | 95 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| azure data factory | azure datafactory | 200 | 1 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| azure data lake | azure datalake | 72 | 2 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| azure dev ops | azure devops | 6 | 126 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| azure devops | azuredevops | 126 | 1 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| big data | bigdata | 627 | 9 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| big data technologies | bigdata technologies | 207 | 1 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| big query | bigquery | 38 | 107 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| bit bucket | bitbucket | 2 | 51 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| ci / cd | ci/cd | 1 | 283 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| conflict resolution | conflictresolution | 78 | 1 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| critical thinking | criticalthinking | 512 | 5 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |
| cross functional collaboration | crossfunctional collaboration | 1 | 176 | 1.0 | 1.0 | pending_manual_review | False | Character similarity only; equivalence not established |

## Exact automatic exclusion rules

Employment-benefit whitelist (exact canonical labels only): `401(k) match`, `401(k) matching`, `401(k) with company match`, `401(k) with employer match`, `401k match`, `401k matching`, `401k with company match`, `company paid holidays`, `dental insurance`, `employee discounts`, `paid holidays`, `paid parental leave`, `paid time off`, `paid time off (pto)`, `paid timeoff`, `paid vacation`, `tuition reimbursement`, `vision insurance`. UI-artifact whitelist: `apply now`, `click here`, `show less`, `show more`.

These rules operationalize skills for this baseline. Dental/vision insurance are treated as standalone employment benefits following the project example; review their log context if the project later includes insurance-domain expertise. Terms such as insurance, health insurance, life insurance, benefits administration and bare 401(k) are not automatically excluded because they can be domain knowledge. No whole-job deletion occurs.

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

## Suspicious content retained for review

| category | action | occurrences | canonical_labels |
| --- | --- | --- | --- |
| benefit_or_domain_ambiguous | retain_for_review | 1685 | 548 |
| education_or_eligibility | retain_for_review | 3939 | 1083 |
| education_or_eligibility;long_description_over_100_characters | retain_for_review | 7 | 7 |
| education_or_eligibility;long_description_over_100_characters;sentence_like_requirement | retain_for_review | 79 | 62 |
| education_or_eligibility;sentence_like_requirement | retain_for_review | 23 | 23 |
| employment_benefit | exclude | 539 | 18 |
| experience_requirement | retain_for_review | 1693 | 1084 |
| experience_requirement;education_or_eligibility | retain_for_review | 25 | 22 |
| experience_requirement;education_or_eligibility;long_description_over_100_characters;sentence_like_requirement | retain_for_review | 4 | 4 |
| experience_requirement;education_or_eligibility;sentence_like_requirement | retain_for_review | 5 | 5 |
| experience_requirement;long_description_over_100_characters;sentence_like_requirement | retain_for_review | 60 | 54 |
| experience_requirement;sentence_like_requirement | retain_for_review | 89 | 68 |
| long_description_over_100_characters | retain_for_review | 6 | 6 |
| long_description_over_100_characters;sentence_like_requirement | retain_for_review | 172 | 168 |
| long_description_over_100_characters;sentence_like_requirement;benefit_or_domain_ambiguous | retain_for_review | 3 | 3 |
| potentially_invalid_token | retain_for_review | 4 | 3 |
| sentence_like_requirement | retain_for_review | 1336 | 843 |
| sentence_like_requirement;benefit_or_domain_ambiguous | retain_for_review | 6 | 5 |

The exclusion log is a complete review log of suspicious TOKEN OCCURRENCES, not a list of all deleted jobs. action=exclude identifies the actual removals from derived transactions. action=retain_for_review identifies content still present. Experience/year requirements, education/eligibility terms, >100-character descriptions, sentence-like items (>=12 words or listed sentence prefixes), numeric/punctuation-only tokens and ambiguous benefit/domain mentions are flagged. Long descriptions may be legitimate compound skills. Every row has its original text, source position, canonical name, category, action and reason. Unflagged tokens remain unchanged apart from the documented canonical mapping.

## Manual review required

Review candidate synonym pairs, ambiguous insurance/benefit domain terms, experience requirements and long phrases. No manual approval is implied by inclusion in a candidate file. Changes should be explicit versioned rules in a future revision of complete_part02.py, with a new manifest; do not edit the verified originals. Thresholding does not turn a suspicious frequent phrase into a verified skill.
