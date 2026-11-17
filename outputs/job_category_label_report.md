# Five heuristic job-title categories

## Rules and evaluation order

Titles are preserved verbatim. Matching collapses whitespace and ignores case. The five rules are evaluated in the order below; this is output ordering, not a tie-breaking priority. For ML Engineer both expressions must match. Exactly one matched category is assigned. Multiple matches yield status=ambiguous and a missing category; no matches yield status=unclassified and a missing category. Every job remains present. job_type is never used.

| category | regex_rules |
| --- | --- |
| Data Analyst | \bdata[\s-]+analysts?\b |
| Data Scientist | \bdata[\s-]+scientists?\b |
| Data Engineer | \bdata[\s-]+engineer(?:s\|ing)?\b |
| ML Engineer | \b(?:machine[\s-]+learning\|ml\|mlops\|deep[\s-]+learning\|artificial[\s-]+intelligence\|ai)\b AND \bengineer(?:s\|ing)?\b |
| Data Architect | \b(?:data\|database)[\s-]+(?:warehouse[\s-]+\|engineering[\s-]+)?architects?\b |

Data Engineering roles are included by the Data Engineer regex; Database/Data Warehouse Architect roles are included by the Data Architect regex. ML/AI/MLOps/Deep Learning context plus an engineer/engineering token is a broad heuristic. Direct phrase rules intentionally leave many business, software, research and domain roles unclassified. Titles with several explicit roles are never forced into one class.

## Counts (denominator: all 12,217 jobs)

| category | jobs | percent_all_jobs |
| --- | --- | --- |
| Data Analyst | 1883 | 15.4129 |
| Data Scientist | 798 | 6.5319 |
| Data Engineer | 1715 | 14.0378 |
| ML Engineer | 818 | 6.6956 |
| Data Architect | 368 | 3.0122 |
| Ambiguous | 39 | 0.3192 |
| Unclassified | 6596 | 53.9903 |

## Ambiguous examples

| job_title | matched_categories | reason |
| --- | --- | --- |
| Data Engineering Architect | ["Data Engineer", "Data Architect"] | Multiple role rules matched; no priority tie-break: Data Engineer; Data Architect |
| Sponsor Funded Professional - Data Scientist : Data Analyst | ["Data Analyst", "Data Scientist"] | Multiple role rules matched; no priority tie-break: Data Analyst; Data Scientist |
| Data Scientist / Machine Learning Engineer (Credit Analysis) (Mexico) | ["Data Scientist", "ML Engineer"] | Multiple role rules matched; no priority tie-break: Data Scientist; ML Engineer |
| Data Engineer&nbsp;with AI | ["Data Engineer", "ML Engineer"] | Multiple role rules matched; no priority tie-break: Data Engineer; ML Engineer |
| Principle Data Scientist/Artificial Intelligence Engineer | ["Data Scientist", "ML Engineer"] | Multiple role rules matched; no priority tie-break: Data Scientist; ML Engineer |
| AI/ML Engineer-Data Scientist | ["Data Scientist", "ML Engineer"] | Multiple role rules matched; no priority tie-break: Data Scientist; ML Engineer |
| DATA ENGINEERING ARCHITECT | ["Data Engineer", "Data Architect"] | Multiple role rules matched; no priority tie-break: Data Engineer; Data Architect |
| Data Scientist/Machine Learning Engineer | ["Data Scientist", "ML Engineer"] | Multiple role rules matched; no priority tie-break: Data Scientist; ML Engineer |
| Generative AI Engineer/Sr. Data Scientist | ["Data Scientist", "ML Engineer"] | Multiple role rules matched; no priority tie-break: Data Scientist; ML Engineer |
| Data Architect / Data Engineer - Azure / SQL Server | ["Data Engineer", "Data Architect"] | Multiple role rules matched; no priority tie-break: Data Engineer; Data Architect |
| Data Scientist - Back End Data Engineer | ["Data Scientist", "Data Engineer"] | Multiple role rules matched; no priority tie-break: Data Scientist; Data Engineer |
| 100% ONSITE: AI Machine Learning Data Engineer, Phoenix, AZ | ["Data Engineer", "ML Engineer"] | Multiple role rules matched; no priority tie-break: Data Engineer; ML Engineer |
| Senior Data Engineer (Machine Learning) - PA or NJ | ["Data Engineer", "ML Engineer"] | Multiple role rules matched; no priority tie-break: Data Engineer; ML Engineer |
| Data Architect /Senior Data Engineer | ["Data Engineer", "Data Architect"] | Multiple role rules matched; no priority tie-break: Data Engineer; Data Architect |
| Senior Staff AI Data Engineer | ["Data Engineer", "ML Engineer"] | Multiple role rules matched; no priority tie-break: Data Engineer; ML Engineer |

## Frequent unclassified titles

| job_title | jobs |
| --- | --- |
| Manager, Data Loss Prevention (DLP) Engineer (Symantec) | 57 |
| Principal Associate, Data Loss Prevention (DLP) Engineer | 53 |
| Senior Database Administrator | 49 |
| Senior MLS Engineer, Autonomous Driving Startup | 45 |
| Senior Manager, Ontology and Data Modeling | 41 |
| Database Administrator | 37 |
| Manager, Cyber Risk & Analysis (Machine Learning) | 32 |
| Datacenter Technician | 32 |
| Master Data Management - Data/Process Analyst | 25 |
| Data Steward - Research Analysis Spec Sr | 25 |
| Data Center Engineer | 23 |
| Director, Ontology and Data Modeling | 22 |
| Data Manager | 21 |
| Data Entry Specialist | 21 |
| Lead Software Engineer, Full Stack (Enterprise Data) | 20 |

## Interpretation

These are title-derived heuristic labels, not verified ground truth. Keyword coverage is intentionally limited; review unclassified and ambiguous titles before any supervised analysis. Predicting labels from the same title keywords would be circular. If categories are used as targets, avoid direct title/label leakage and clearly describe label construction. Preserve duplicate-ID/summary groups in splits. No curriculum coverage score can be inferred without curriculum data.
