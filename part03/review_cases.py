"""Reproducible evidence selection for concise human-readable interpretation."""

from pathlib import Path
import pandas as pd, numpy as np
from scipy import sparse
import run_part03 as run

P = Path(__file__).resolve().parent
run.ROOT = P.parent
R = P / "results"
O = R / "audit"
r = pd.read_csv(P.parent / "data/processed/job_skill_matrix_rows.csv")
c = pd.read_csv(P.parent / "data/processed/job_skill_matrix_columns.csv")
B = sparse.load_npz(P.parent / "data/processed/job_skill_binary_matrix.npz").tocsr()
a = pd.read_csv(R / "clustering/cluster_assignments.csv")
g, s, h = run.duplicate_groups(r)
lookup = dict(zip(c.canonical_skill, c.column_index))
d = pd.read_csv(R / "association/subgroup_rules.csv")
pairs = [
    ("Data Engineer", "spark", "hadoop"),
    ("Data Engineer", "docker", "kubernetes"),
    ("ML Engineer", "pytorch", "tensorflow"),
    ("Data Analyst", "tableau", "data visualization"),
    ("Data Architect", "data governance", "data modeling"),
    ("Data Engineer", "helm", "airflow"),
    ("ML Engineer", "hiring", "probabilistic graphs"),
]
cases = []
for role, left, right in pairs:
    q = (
        d[
            (d.group_type == "title")
            & (d.group == role)
            & (d.antecedents == left)
            & (d.consequents == right)
        ]
        .iloc[0]
        .to_dict()
    )
    mask = a.job_category.eq(role).to_numpy() & (
        np.asarray(B[:, [lookup[left], lookup[right]]].sum(axis=1)).ravel() == 2
    )
    counts = pd.Series(np.asarray(h)[mask]).value_counts()
    q["joint_unique_summaries"] = len(counts)
    q["largest_joint_summary_group"] = int(counts.iloc[0])
    q["interpretation"] = (
        "Illustrative association, not causal or statistically validated."
    )
    if left == "docker":
        q["interpretation"] = (
            "High within-role lift, but outside confidence is higher: not distinctive to Data Engineer."
        )
    if left in ["helm", "hiring"]:
        q["interpretation"] = (
            "Extreme confidence gap requires template check; do not interpret repeated postings as independent demand."
        )
    cases.append(q)
pd.DataFrame(cases).to_csv(O / "selected_rule_cases.csv", index=False)
e = pd.read_csv(R / "classification/misclassified_jobs.csv")
cases = []
notes = {
    14: "Held-out repeated MLOps template; specialist tokens are rare/absent in training vocabulary. Shows generalization to unseen templates is difficult.",
    161: "Analyst title has Python/R/statistics and engineering tools; overlap with scientist features is plausible.",
    200: "Scientist title emphasizes SQL/Tableau/Power BI and business analysis; skill-role boundary overlaps.",
    209: "Engineer role includes data modelling and database design, overlapping architecture.",
}
for i, note in notes.items():
    q = e[e.row_index == i].iloc[0].to_dict()
    q["review_conclusion"] = note
    q["reviewer"] = "AI-assisted case interpretation; not validated human relabeling"
    cases.append(q)
pd.DataFrame(cases).to_csv(O / "classification_case_review.csv", index=False)
f = pd.read_csv(R / "outliers/lof_top30_cases.csv")
cases = []
notes = {
    4719: "Legitimate-looking data engineering stack. Same summary appears 53 times with different extracted skill lists; review extraction consistency, not automatic deletion.",
    5352: "Broad AI/data engineering stack spans several neighborhoods. High LOF alone does not establish bad data.",
    1407: "Security/forensics role is adjacent to data work. Domain relevance requires scope judgement; no label correction made.",
    11803: "Ontology/data-modeling role is absent from five narrow title categories but contains relevant data skills; unclassified does not mean irrelevant.",
}
for i, note in notes.items():
    q = f[f.row_index == i].iloc[0].to_dict()
    q["review_conclusion"] = note
    cases.append(q)
pd.DataFrame(cases).to_csv(O / "outlier_case_review.csv", index=False)
print(
    pd.DataFrame(pd.read_csv(O / "selected_rule_cases.csv"))[
        [
            "group",
            "antecedents",
            "consequents",
            "joint_count",
            "joint_unique_summaries",
            "largest_joint_summary_group",
        ]
    ].to_string(index=False)
)
