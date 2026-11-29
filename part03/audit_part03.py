"""Recount results independently from saved assignments and original input files."""

import argparse, hashlib, itertools, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    balanced_accuracy_score,
    adjusted_rand_score,
    normalized_mutual_info_score,
)
import run_part03 as run

ap = argparse.ArgumentParser()
ap.add_argument(
    "--project-root", type=Path, default=Path(__file__).resolve().parents[1]
)
ap.add_argument(
    "--output-root", type=Path, default=Path(__file__).resolve().parent / "results"
)
args = ap.parse_args()
root = args.project_root.resolve()
base = args.output_root.resolve()
run.ROOT = root
out = base / "audit"
out.mkdir(exist_ok=True)
checks = []


def check(condition, name):
    checks.append({"check": name, "passed": bool(condition)})
    if not condition:
        raise AssertionError(name)


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


protected = json.loads((Path(__file__).parent / "protected_inputs.json").read_text())
for p, h in protected.items():
    check(digest(root / p) == h, "Protected input unchanged: " + p)
for stage in [
    "input",
    "clustering",
    "association",
    "network",
    "classification",
    "outliers",
]:
    check(
        json.loads((base / stage / "COMPLETE.json").read_text())["status"] == "PASS",
        "Stage completed " + stage,
    )
    for c in json.loads((base / stage / "checks.json").read_text()):
        check(c["passed"], stage + ": " + c["check"])
B = sparse.load_npz(root / "data/processed/job_skill_binary_matrix.npz").tocsr()
r = pd.read_csv(root / "data/processed/job_skill_matrix_rows.csv")
cols = pd.read_csv(root / "data/processed/job_skill_matrix_columns.csv")
a = pd.read_csv(base / "clustering/cluster_assignments.csv")
nonzero = np.diff(B.indptr) > 0
check(a.job_link.tolist() == r.job_link.tolist(), "Full cluster row order preserved")
check(np.array_equal(a.cluster.notna(), nonzero), "Only nonzero vectors clustered")
check(a.row_index.is_unique, "Unique row identifiers")
g, summaries, hashes = run.duplicate_groups(r)
freq = pd.Series(hashes).value_counts()
a["summary_hash"] = hashes
a["duplicate_group"] = g
a["summary_multiplicity"] = [freq[h] for h in hashes]
names = {
    0: "Template-heavy Scala / cloud engineering",
    1: "Analytics and statistical tools",
    2: "Single-template MLOps / AI roles",
    3: "Data and cloud engineering",
    4: "Data architecture and governance",
    5: "Communication and operational work",
    6: "Machine learning frameworks",
    7: "Mixed residual roles",
}
selection = json.loads((base / "clustering/selection.json").read_text())
# Interpretations below refer to the archived selected k=8 run; avoid silently applying them to a different rerun.
check(
    selection["selected_k"] == 8 and selection["selected_seed"] == 17,
    "Archived profile annotations match selected solution",
)
diagnostics = []
for cl, frame in a[nonzero].groupby("cluster"):
    diagnostics.append(
        {
            "cluster": int(cl),
            "provisional_name": names[int(cl)],
            "jobs": len(frame),
            "unique_summaries": frame.summary_hash.nunique(),
            "largest_identical_summary_group": frame.summary_hash.value_counts().iloc[
                0
            ],
            "rows_with_repeated_summary": int((frame.summary_multiplicity > 1).sum()),
            "classified_titles": int(
                frame.classification_status.eq("classified").sum()
            ),
            "unclassified_titles": int(
                frame.classification_status.eq("unclassified").sum()
            ),
            "ambiguous_titles": int(frame.classification_status.eq("ambiguous").sum()),
        }
    )
pd.DataFrame(diagnostics).to_csv(
    base / "clustering/cluster_duplicate_diagnostics.csv", index=False
)
known = a.classification_status.eq("classified") & nonzero
rr = pd.read_csv(base / "clustering/kmeans_runs.csv")
selected = rr[(rr.k == 8) & (rr.seed == 17)].iloc[0]
check(
    np.isclose(
        normalized_mutual_info_score(
            a.loc[known, "job_category"], a.loc[known, "cluster"]
        ),
        selected.title_nmi_classified_only,
    ),
    "Selected title NMI recomputed",
)
check(
    np.isclose(
        adjusted_rand_score(a.loc[known, "job_category"], a.loc[known, "cluster"]),
        selected.title_ari_classified_only,
    ),
    "Selected title ARI recomputed",
)
assign = pd.read_csv(base / "clustering/all_run_assignments.csv")
stability = pd.read_csv(base / "clustering/seed_stability.csv")
for row in stability.itertuples():
    check(
        np.isclose(
            adjusted_rand_score(
                assign.loc[nonzero, f"k{row.k}_seed{row.seed_a}"],
                assign.loc[nonzero, f"k{row.k}_seed{row.seed_b}"],
            ),
            row.ari,
        ),
        "Recount stability " + str(row.Index),
    )
splits = pd.read_csv(base / "classification/split_manifest.csv")
check(
    np.array_equal(splits.group_id, g),
    "Split duplicate groups independently reproduced",
)
train = splits.split.eq("train")
test = splits.split.eq("test")
check(not (set(g[train]) & set(g[test])), "No duplicate component crosses train/test")
check(
    not (
        set(splits.loc[train, "summary_sha256"])
        & set(splits.loc[test, "summary_sha256"])
    ),
    "No exact summary crosses train/test",
)
cv = pd.read_csv(base / "classification/cross_validation_runs.csv")
check(len(cv) == 27, "All 27 small-grid CV evaluations saved")
for fold in range(3):
    f = json.loads((base / f"classification/cv_fold_{fold}_features.json").read_text())
    check(
        set(f["fit_rows"]).isdisjoint(f["validation_rows"]),
        "Disjoint CV rows " + str(fold),
    )
    check(
        set(f["fit_rows"] + f["validation_rows"]) == set(np.flatnonzero(train)),
        "CV partitions cover training only " + str(fold),
    )
tx = run.transactions(r)
from collections import Counter

counts = Counter(s for i in np.flatnonzero(train) for s in tx[i])
v = pd.read_csv(base / "classification/training_vocabulary.csv")
check(
    set(v.skill) == {s for s, n in counts.items() if n >= 50},
    "Final training vocabulary recounted from raw transactions",
)
check(
    np.allclose(v.training_idf, np.log((1 + train.sum()) / (1 + v.training_df)) + 1),
    "Training-only IDF formula checked",
)
pred = pd.read_csv(base / "classification/test_predictions.csv")
check(
    set(pred.row_index) == set(np.flatnonzero(test)),
    "Predictions cover exactly held-out jobs",
)
for row in pd.read_csv(base / "classification/test_metrics.csv").itertuples():
    for metric, fn in [
        ("accuracy", accuracy_score),
        ("balanced_accuracy", balanced_accuracy_score),
        ("macro_f1", lambda y, p: f1_score(y, p, average="macro")),
    ]:
        check(
            np.isclose(getattr(row, metric), fn(pred.job_category, pred[row.model])),
            "Recomputed " + row.model + " " + metric,
        )
    # Also verify every stored confusion-matrix cell.
    classes = sorted(pred.job_category.unique())
    conf = pd.crosstab(pred.job_category, pred[row.model]).reindex(
        index=classes, columns=classes, fill_value=0
    )
    saved = pd.read_csv(base / f"classification/{row.model}_confusion.csv", index_col=0)
    check(
        np.array_equal(conf.values, saved.loc[classes, classes].values),
        "Confusion matrix " + row.model,
    )
group_counts = (
    splits[test]
    .groupby(["group_id", "job_category"])
    .size()
    .reset_index(name="test_jobs")
    .sort_values("test_jobs", ascending=False)
)
group_counts.to_csv(out / "holdout_group_concentration.csv", index=False)
# Recount selected subgroup rules (all selected presentation candidates) directly.
sub = pd.read_csv(base / "association/distinctive_rules_top10.csv")
lookup = dict(zip(cols.canonical_skill, cols.column_index))
keep = ~r.skills_missing.to_numpy()
for row in sub.itertuples():
    mask = (
        a.cluster.eq(int(row.group)).to_numpy()
        if row.group_type == "cluster"
        else a.job_category.eq(row.group).to_numpy()
    ) & keep
    ac = [lookup[x] for x in row.antecedents.split(" | ")]
    bc = [lookup[x] for x in row.consequents.split(" | ")]
    A = np.asarray(B[:, ac].sum(axis=1)).ravel() == len(ac)
    C = np.asarray(B[:, bc].sum(axis=1)).ravel() == len(bc)
    other = keep & ~mask
    check(
        np.isclose((A & C)[mask].mean(), row.support),
        "Subgroup support " + str(row.Index),
    )
    check(
        np.isclose((A & C & mask).sum() / (A & mask).sum(), row.confidence),
        "Subgroup confidence " + str(row.Index),
    )
    check(
        np.isclose((A & C & other).sum() / (A & other).sum(), row.outside_confidence),
        "Outside confidence " + str(row.Index),
    )
W = (B.astype(np.int64).T @ B.astype(np.int64)).toarray()
np.fill_diagonal(W, 0)
tab = (
    pd.read_csv(base / "network/skill_network_scores.csv")
    .set_index("skill")
    .loc[cols.canonical_skill]
)
check(
    np.array_equal(tab.weighted_degree, W.sum(axis=1)),
    "All graph weighted degrees recomputed",
)
p = tab.pagerank.to_numpy()
expected = 0.15 / len(p) + 0.85 * (W / W.sum(axis=1, keepdims=True)).T @ p
check(np.max(abs(expected - p)) < 1e-9, "PageRank stationary equation residual")
h = tab.hits_authority.to_numpy()
Wh = W @ h
check(np.max(abs(Wh / Wh.sum() - h)) < 1e-9, "HITS symmetric eigenvector residual")
lof = pd.read_csv(base / "outliers/lof_all_jobs.csv")
check(
    lof.job_link.tolist() == r.job_link.tolist(), "LOF retains all original job links"
)
check(
    np.array_equal(lof.lof_score.notna(), nonzero),
    "LOF scored/excluded masks consistent",
)
# Machine readable checks distinguish technical verification from unresolved semantic validity.
pd.DataFrame(checks).to_csv(out / "acceptance_checks.csv", index=False)
manifest = {
    str(p.relative_to(base)): digest(p)
    for p in base.rglob("*")
    if p.is_file() and p.parent != out
}
(out / "results_sha256.json").write_text(json.dumps(manifest, indent=2))
summary = {
    "technical_checks": len(checks),
    "passed": sum(c["passed"] for c in checks),
    "failed": sum(not c["passed"] for c in checks),
    "protected_input_files": len(protected),
    "status": "Technical PASS; interpretive caveats remain",
    "human_peer_review": "Not performed by another group member; AI-assisted verification is not independent human review",
    "limitations": [
        "Original TF-IDF binary bytes unavailable; reconstructed equivalent mathematical representation used.",
        "Inherited vocabulary contains flagged non-skill terms; no semantic freeze or relabeling claimed.",
        "Single grouped holdout has a large ML Engineer template component; model differences are not significance claims.",
        "Cluster C2 is one repeated summary, not evidence of a distinct occupation.",
    ],
}
(out / "acceptance_summary.json").write_text(json.dumps(summary, indent=2))
print(summary)
