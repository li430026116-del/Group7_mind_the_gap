"""STAT4073 Part 03. Read-only inputs; independently runnable, checkpointed stages."""

from __future__ import annotations
import os

for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(key, "1")
import argparse, ast, hashlib, itertools, json, platform, re, time, warnings
from collections import Counter
from pathlib import Path
import importlib.metadata as metadata
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.stats import spearmanr
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn import set_config
from sklearn.preprocessing import normalize
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import (
    silhouette_score,
    davies_bouldin_score,
    normalized_mutual_info_score,
    adjusted_rand_score,
    accuracy_score,
    f1_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
    pairwise_distances,
)
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.feature_extraction import DictVectorizer
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.tree import DecisionTreeClassifier
from sklearn.naive_bayes import MultinomialNB
from sklearn.neighbors import KNeighborsClassifier, LocalOutlierFactor
from threadpoolctl import threadpool_limits

set_config(working_memory=128)
plt.rcParams.update(
    {
        "figure.dpi": 130,
        "savefig.dpi": 180,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.size": 10,
    }
)
SEEDS = [4073, 17, 42, 101, 2026]
CONFIG = {
    "k_values": list(range(4, 9)),
    "seeds": SEEDS,
    "kmeans_n_init": 10,
    "max_iter": 300,
    "silhouette_sample": 2000,
    "comparison_sample": 2000,
    "support": 0.02,
    "confidence": 0.6,
    "lift": 1.2,
    "max_itemset_length": 3,
    "minimum_subgroup_count": 20,
    "classification_min_df": 50,
    "lof_neighbors": 20,
    "pagerank_alpha": 0.85,
}
CHECKS = []


def check(ok, msg):
    CHECKS.append({"check": msg, "passed": bool(ok)})
    if not ok:
        raise AssertionError(msg)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def dump(o, p):
    Path(p).write_text(
        json.dumps(
            o,
            indent=2,
            ensure_ascii=False,
            default=lambda x: x.item() if isinstance(x, np.generic) else str(x),
        ),
        encoding="utf8",
    )


def csv(df, name):
    df.to_csv(OUT / f"{name}.csv", index=False)


def fig(name):
    plt.tight_layout()
    plt.savefig(OUT / f"{name}.png", bbox_inches="tight")
    plt.close()


def load():
    p = ROOT / "data/processed"
    B = sparse.load_npz(p / "job_skill_binary_matrix.npz").tocsr()
    rows = pd.read_csv(p / "job_skill_matrix_rows.csv")
    cols = pd.read_csv(p / "job_skill_matrix_columns.csv")
    lab = (
        pd.read_csv(p / "job_category_labels.csv")
        .set_index("job_link")
        .loc[rows.job_link]
        .reset_index()
    )
    check(np.array_equal(rows.row_index, np.arange(len(rows))), "Row map order")
    check(np.array_equal(cols.column_index, np.arange(len(cols))), "Column map order")
    X = normalize(B.astype(float).multiply(cols.idf.to_numpy()).tocsr(), norm="l2")
    return B, X, rows, cols, lab


def transactions(rows):
    tree = ast.parse((ROOT / "scripts/complete_part02.py").read_text(encoding="utf8"))
    rules = {
        n.targets[0].id: ast.literal_eval(n.value)
        for n in tree.body
        if isinstance(n, ast.Assign)
        and isinstance(n.targets[0], ast.Name)
        and n.targets[0].id in ["ALIASES", "BENEFITS", "UI_ITEMS"]
    }
    raw = (
        pd.read_csv(ROOT / "data/raw/job_skills.csv", keep_default_na=False)
        .set_index("job_link")
        .loc[rows.job_link]
    )

    def clean(s):
        t = {re.sub(r"\s+", " ", v).strip().casefold() for v in s.split(",")}
        t.discard("")
        t = {rules["ALIASES"].get(v, (v,))[0] for v in t}
        return sorted(t - rules["BENEFITS"] - rules["UI_ITEMS"])

    return [clean(s) for s in raw.job_skills]


def input_stage():
    B, X, r, c, l = load()
    check(B.shape == (12217, 719), "Expected matrix shape")
    check(B.nnz == 165396, "Expected nonzero entries")
    check(np.all(B.data == 1), "Binary entries")
    n = np.diff(B.indptr)
    check(np.count_nonzero(n) == 12069, "Nonzero jobs 12069")
    check((n == 0).sum() == 148, "Zero vectors 148")
    check(r.skills_missing.sum() == 5, "Missing source five")
    check(
        np.array_equal(n, r.selected_skill_count.fillna(0)),
        "Selected counts match rows",
    )
    check(
        np.array_equal(np.asarray(B.sum(axis=0)).ravel(), c.distinct_job_count),
        "Column counts match",
    )
    idf = np.log((1 + len(r)) / (1 + c.distinct_job_count.to_numpy())) + 1
    check(
        np.allclose(idf, c.idf, rtol=0, atol=1e-14),
        "Stored IDF matches full-corpus formula",
    )
    check(
        np.allclose(np.asarray(X.multiply(X).sum(axis=1)).ravel()[n > 0], 1),
        "Nonzero L2 norms equal one",
    )
    tx = transactions(r)
    lookup = dict(zip(c.canonical_skill, c.column_index))
    ii = []
    jj = []
    for i, t in enumerate(tx):
        for s in t:
            if s in lookup:
                ii.append(i)
                jj.append(lookup[s])
    rebuilt = sparse.csr_matrix(
        (np.ones(len(ii), dtype=np.uint8), (ii, jj)), shape=B.shape
    )
    check(
        (rebuilt != B).nnz == 0,
        "Raw skills independently reproduce entire selected binary matrix",
    )
    check(sum(map(len, tx)) == 311669, "Canonical transaction pairs match Part02")
    m = json.loads((ROOT / "outputs/part02_manifest.json").read_text())
    for name, digest in m["raw_sha256_before"].items():
        check(
            sha(ROOT / f"data/raw/{name}.csv") == digest,
            f"Raw historical SHA256 {name}",
        )
    sparse.save_npz(OUT / "tfidf_reconstructed_part03.npz", X)
    mapping = r[["row_index", "job_link", "skills_missing"]].copy()
    mapping["clustering_eligible"] = n > 0
    mapping["exclusion_reason"] = np.where(
        n > 0,
        "",
        np.where(r.skills_missing, "missing_source_skills", "no_selected_skills"),
    )
    csv(mapping, "input_row_mapping")
    dump(CONFIG, OUT / "configuration.json")
    dump(
        {
            "matrix_shape": B.shape,
            "nnz": B.nnz,
            "nonzero_jobs": int((n > 0).sum()),
            "zero_jobs": int((n == 0).sum()),
            "canonical_pairs": sum(map(len, tx)),
            "tfidf_status": "Reconstructed from Git-verified binary and saved IDF; original >1MB binary unavailable via connector; original TF-IDF bytes NOT verified.",
            "semantic_policy": "Preserve Part02 selected vocabulary as a technical baseline, including flagged terms. Labels are title-rule proxies, not human-validated truth. No curriculum coverage claim.",
            "source_repository": "Mushroom1017/dm-project",
            "source_commit": "dceed40c2340366a561b3671fd844110c71972b2",
            "packages": {
                s: metadata.version(s)
                for s in [
                    "numpy",
                    "pandas",
                    "scipy",
                    "scikit-learn",
                    "matplotlib",
                    "mlxtend",
                    "networkx",
                ]
            },
            "python": platform.python_version(),
        },
        OUT / "input_audit.json",
    )


def clustering():
    B, X, r, c, l = load()
    valid = np.flatnonzero(np.diff(B.indptr) > 0)
    Z = X[valid]
    dense = Z.toarray()
    rng = np.random.default_rng(4073)
    sample = np.sort(
        rng.choice(
            len(valid), min(CONFIG["silhouette_sample"], len(valid)), replace=False
        )
    )
    csv(pd.DataFrame({"row_index": valid[sample]}), "evaluation_sample")
    ref = l.iloc[valid]
    known = ref.classification_status.eq("classified").to_numpy()
    records = []
    labels = {}
    models = {}
    stability = []
    for k in CONFIG["k_values"]:
        for seed in SEEDS:
            start = time.perf_counter()
            model = KMeans(
                n_clusters=k,
                n_init=10,
                max_iter=300,
                random_state=seed,
                algorithm="lloyd",
            ).fit(Z)
            y = model.labels_
            labels[k, seed] = y
            models[k, seed] = model
            records.append(
                {
                    "k": k,
                    "seed": seed,
                    "inertia": model.inertia_,
                    "cosine_silhouette_sample": silhouette_score(
                        Z[sample], y[sample], metric="cosine"
                    ),
                    "davies_bouldin_euclidean_full": davies_bouldin_score(dense, y),
                    "title_nmi_classified_only": normalized_mutual_info_score(
                        ref.job_category[known], y[known]
                    ),
                    "title_ari_classified_only": adjusted_rand_score(
                        ref.job_category[known], y[known]
                    ),
                    "seconds": time.perf_counter() - start,
                    "iterations": model.n_iter_,
                    "min_cluster_size": np.bincount(y).min(),
                    "max_cluster_size": np.bincount(y).max(),
                }
            )
            print(
                "KMEANS",
                k,
                seed,
                round(records[-1]["cosine_silhouette_sample"], 5),
                flush=True,
            )
        for a, b in itertools.combinations(SEEDS, 2):
            stability.append(
                {
                    "k": k,
                    "seed_a": a,
                    "seed_b": b,
                    "ari": adjusted_rand_score(labels[k, a], labels[k, b]),
                }
            )
    runs = pd.DataFrame(records)
    stab = pd.DataFrame(stability)
    csv(runs, "kmeans_runs")
    csv(stab, "seed_stability")
    summary = (
        runs.groupby("k")
        .agg(
            silhouette_mean=("cosine_silhouette_sample", "mean"),
            silhouette_sd=("cosine_silhouette_sample", "std"),
            inertia_mean=("inertia", "mean"),
            db_mean=("davies_bouldin_euclidean_full", "mean"),
            title_nmi_mean=("title_nmi_classified_only", "mean"),
            title_ari_mean=("title_ari_classified_only", "mean"),
        )
        .reset_index()
    )
    summary = summary.merge(
        stab.groupby("k")
        .ari.agg(["mean", "min"])
        .reset_index()
        .rename(columns={"mean": "stability_ari_mean", "min": "stability_ari_min"}),
        on="k",
    )
    csv(summary, "k_summary")
    k = int(
        summary.sort_values(["silhouette_mean", "k"], ascending=[False, True]).iloc[0].k
    )
    seed = int(runs[runs.k == k].sort_values(["inertia", "seed"]).iloc[0].seed)
    model = models[k, seed]
    y = labels[k, seed]
    mapping = r[["row_index", "job_link", "skills_missing"]].copy()
    mapping["cluster"] = pd.array([pd.NA] * len(r), dtype="Int64")
    mapping.loc[valid, "cluster"] = y
    mapping["status"] = np.where(
        np.diff(B.indptr) > 0,
        "clustered",
        np.where(r.skills_missing, "missing_source_skills", "no_selected_skills"),
    )
    mapping = mapping.merge(
        l[["job_link", "job_title", "job_category", "classification_status"]],
        on="job_link",
        validate="one_to_one",
    )
    csv(mapping, "cluster_assignments")
    allruns = r[["row_index", "job_link"]].copy()
    for (kk, ss), yy in labels.items():
        vv = pd.array([pd.NA] * len(r), dtype="Int64")
        vv[valid] = yy
        allruns[f"k{kk}_seed{ss}"] = vv
    csv(allruns, "all_run_assignments")
    np.savez_compressed(
        OUT / "kmeans_centers.npz",
        **{f"k{kk}_seed{ss}": mm.cluster_centers_ for (kk, ss), mm in models.items()},
    )
    profiles = []
    examples = []
    globalp = np.asarray(B[valid].mean(axis=0)).ravel()
    for cl in range(k):
        ix = np.flatnonzero(y == cl)
        center = model.cluster_centers_[cl]
        top = np.argsort(-center)[:15]
        prev = np.asarray(B[valid[ix]].mean(axis=0)).ravel()
        for rank, j in enumerate(top, 1):
            profiles.append(
                {
                    "cluster": cl,
                    "size": len(ix),
                    "rank": rank,
                    "skill": c.canonical_skill[j],
                    "mean_tfidf": center[j],
                    "prevalence": prev[j],
                    "prevalence_ratio_vs_all": prev[j] / globalp[j],
                }
            )
        dist = (
            np.asarray(Z[ix].multiply(Z[ix]).sum(axis=1)).ravel()
            + center @ center
            - 2 * np.asarray(Z[ix] @ center).ravel()
        )
        for v in ix[np.argsort(dist)[:5]]:
            examples.append(
                {
                    "cluster": cl,
                    "row_index": valid[v],
                    "job_link": r.job_link.iloc[valid[v]],
                    "job_title": l.job_title.iloc[valid[v]],
                    "job_category": l.job_category.iloc[valid[v]],
                    "selected_skills": "; ".join(
                        c.canonical_skill.iloc[B[valid[v]].indices]
                    ),
                }
            )
    csv(pd.DataFrame(profiles), "cluster_top_skills")
    csv(pd.DataFrame(examples), "representative_jobs")
    cross = pd.crosstab(mapping.cluster, mapping.job_category)
    cross.to_csv(OUT / "cluster_title_crosstab.csv")
    # Comparator: both methods fit exactly the same fixed sample; full-fit baseline is separate.
    C = Z[sample]
    compare = []
    for name, yy in [
        (
            "KMeans_sample_fit",
            KMeans(n_clusters=k, n_init=10, random_state=4073).fit_predict(C),
        ),
        (
            "Agglomerative_average_cosine",
            AgglomerativeClustering(
                n_clusters=k, metric="cosine", linkage="average"
            ).fit_predict(C.toarray()),
        ),
    ]:
        cc = known[sample]
        compare.append(
            {
                "method": name,
                "n": len(sample),
                "k": k,
                "cosine_silhouette": silhouette_score(C, yy, metric="cosine"),
                "davies_bouldin_euclidean": davies_bouldin_score(C.toarray(), yy),
                "title_nmi": normalized_mutual_info_score(
                    ref.job_category.to_numpy()[sample][cc], yy[cc]
                ),
                "title_ari": adjusted_rand_score(
                    ref.job_category.to_numpy()[sample][cc], yy[cc]
                ),
                "smallest_cluster": np.bincount(yy).min(),
                "largest_cluster": np.bincount(yy).max(),
            }
        )
        csv(
            pd.DataFrame({"row_index": valid[sample], "cluster": yy}),
            name + "_assignments",
        )
    csv(pd.DataFrame(compare), "algorithm_comparison_same_sample")
    dump(
        {
            "selected_k": k,
            "selected_seed": seed,
            "selection_rule": "Highest mean cosine silhouette on common random sample; tie smaller k. Within chosen k take lowest full-data SSE run. No title labels used for selection.",
            "sample_size": len(sample),
            "classified_reference_n": int(known.sum()),
        },
        OUT / "selection.json",
    )
    check(
        mapping.cluster.notna().sum() == 12069 and mapping.cluster.isna().sum() == 148,
        "All cluster assignments preserve 148 unassigned mappings",
    )
    plt.figure(figsize=(9, 3.5))
    plt.subplot(121)
    plt.errorbar(
        summary.k,
        summary.silhouette_mean,
        yerr=summary.silhouette_sd,
        marker="o",
        capsize=4,
    )
    plt.xlabel("k")
    plt.ylabel("Cosine silhouette (2,000-job sample)")
    plt.subplot(122)
    plt.plot(summary.k, summary.stability_ari_mean, "o-")
    plt.ylim(0, 1.02)
    plt.xlabel("k")
    plt.ylabel("Mean ARI across 10 seed pairs")
    fig("cluster_selection")
    pp = pd.DataFrame(profiles)
    skills = list(dict.fromkeys(pp[pp["rank"] <= 5].skill))
    a = pd.DataFrame(model.cluster_centers_, columns=c.canonical_skill)[skills]
    plt.figure(figsize=(11, 4))
    plt.imshow(a, aspect="auto", cmap="Blues")
    plt.xticks(range(len(skills)), skills, rotation=65, ha="right", fontsize=8)
    plt.yticks(range(k), [f"C{i}" for i in range(k)])
    plt.colorbar(label="Mean TF-IDF")
    fig("cluster_skill_profiles")
    si = np.sort(rng.choice(len(valid), 240, False))
    si = si[np.argsort(y[si])]
    plt.figure(figsize=(5, 4))
    plt.imshow((Z[si] @ Z[si].T).toarray(), cmap="Blues", vmin=0, vmax=1)
    plt.colorbar(label="Cosine similarity")
    plt.xlabel("Jobs ordered by cluster")
    plt.ylabel("Jobs ordered by cluster")
    fig("sorted_similarity")


def association():
    from mlxtend.frequent_patterns import apriori, fpgrowth, association_rules

    B, X, r, c, l = load()
    keep = ~r.skills_missing.to_numpy()
    # Only ~8.8 MB as dense bool. mlxtend's sparse FP-tree adapter is much
    # slower on this fixed matrix; values and itemset definitions are identical.
    frame = pd.DataFrame(B[keep].toarray().astype(bool), columns=c.canonical_skill)
    timings = []
    items = {}
    for name, fn in [("Apriori", apriori), ("FP-Growth", fpgrowth)]:
        for repeat in range(3):
            t = time.perf_counter()
            items[name] = fn(
                frame,
                min_support=0.02,
                use_colnames=True,
                max_len=3,
                **({"low_memory": True} if name == "Apriori" else {}),
            )
            timings.append(
                {
                    "algorithm": name,
                    "repeat": repeat,
                    "seconds": time.perf_counter() - t,
                    "itemsets": len(items[name]),
                }
            )
        print(name, len(items[name]), flush=True)
    lookup = lambda d: {tuple(sorted(x.itemsets)): x.support for x in d.itertuples()}
    aa, bb = lookup(items["Apriori"]), lookup(items["FP-Growth"])
    check(
        aa.keys() == bb.keys(), "Apriori and FP-Growth find identical bounded itemsets"
    )
    check(
        all(abs(aa[s] - bb[s]) < 1e-12 for s in aa),
        "Apriori and FP-Growth supports agree",
    )
    csv(pd.DataFrame(timings), "algorithm_timings")

    def save_items(d, name):
        d = d.copy()
        d["itemsets"] = d.itemsets.map(lambda v: " | ".join(sorted(v)))
        csv(d, name)

    save_items(items["Apriori"], "overall_itemsets")

    def rules(d, N):
        if len(d) == 0:
            return pd.DataFrame(
                columns=["antecedents", "consequents", "support", "confidence", "lift"]
            )
        a = association_rules(d, num_itemsets=N, metric="confidence", min_threshold=0.6)
        a = a[a.lift >= 1.2].copy()
        a["joint_count"] = np.rint(a.support * N).astype(int)
        return a.sort_values(["lift", "confidence", "support"], ascending=False)

    def printable(d):
        a = d.copy()
        for col in ["antecedents", "consequents"]:
            a[col] = a[col].map(lambda v: " | ".join(sorted(v)))
        return a

    overall = rules(items["Apriori"], int(keep.sum()))
    csv(printable(overall), "overall_rules")
    assign = pd.read_csv(BASE / "clustering/cluster_assignments.csv")
    groups = [
        ("cluster", str(int(cl)), (assign.cluster == cl).to_numpy())
        for cl in sorted(assign.cluster.dropna().unique())
    ]
    groups += [
        (
            "title",
            str(cl),
            l.job_category.eq(cl).to_numpy()
            & l.classification_status.eq("classified").to_numpy(),
        )
        for cl in sorted(
            l.loc[l.classification_status.eq("classified"), "job_category"].unique()
        )
    ]
    collected = []
    counts = []
    colindex = dict(zip(c.canonical_skill, c.column_index))
    for kind, name, mask in groups:
        mask = mask & keep
        N = int(mask.sum())
        threshold = max(0.02, 20 / N)
        d = pd.DataFrame(B[mask].toarray().astype(bool), columns=c.canonical_skill)
        its = fpgrowth(d, min_support=threshold, use_colnames=True, max_len=3)
        rr = rules(its, N)
        rr["group_type"] = kind
        rr["group"] = name
        rr["n_jobs"] = N
        rr["minimum_support_used"] = threshold
        out = keep & ~mask
        outside = B[out].toarray().astype(bool)
        presence = {}
        def has_all(columns):
            key = tuple(sorted(columns))
            if key not in presence:
                presence[key] = outside[:, key].all(axis=1)
            return presence[key]
        for idx, row in rr.iterrows():
            ac = [colindex[s] for s in row.antecedents]
            bc = [colindex[s] for s in row.consequents]
            hasA = has_all(ac)
            hasB = has_all(bc)
            conf = (hasA & hasB).sum() / hasA.sum() if hasA.any() else np.nan
            rr.loc[idx, "outside_antecedent_count"] = hasA.sum()
            rr.loc[idx, "outside_confidence"] = conf
            rr.loc[idx, "confidence_gap_vs_outside"] = row.confidence - conf
        collected.append(printable(rr))
        counts.append(
            {
                "group_type": kind,
                "group": name,
                "n_jobs": N,
                "support_threshold": threshold,
                "itemsets": len(its),
                "rules": len(rr),
            }
        )
        save_items(its, "itemsets_" + kind + "_" + name.replace(" ", "_"))
        print("RULES", kind, name, N, len(rr), flush=True)
    allrules = pd.concat(collected, ignore_index=True)
    csv(allrules, "subgroup_rules")
    csv(pd.DataFrame(counts), "group_summary")
    contrast = allrules[
        (allrules.outside_antecedent_count >= 20) & (allrules.joint_count >= 20)
    ].sort_values(["confidence_gap_vs_outside", "joint_count"], ascending=False)
    csv(
        contrast.groupby(["group_type", "group"], sort=False).head(10),
        "distinctive_rules_top10",
    )
    # Direct recount verifies all overall rule statistics from original transactions.
    for row in overall.itertuples():
        ac = [colindex[s] for s in row.antecedents]
        bc = [colindex[s] for s in row.consequents]
        A = np.asarray(B[keep][:, ac].sum(axis=1)).ravel() == len(ac)
        C = np.asarray(B[keep][:, bc].sum(axis=1)).ravel() == len(bc)
        check(
            abs((A & C).mean() - row.support) < 1e-12
            and abs((A & C).sum() / A.sum() - row.confidence) < 1e-12
            and abs(row.confidence / C.mean() - row.lift) < 1e-12,
            "Direct rule recount " + str(row.Index),
        )
    dump(
        {
            "observed_transactions": int(keep.sum()),
            "missing_excluded": int((~keep).sum()),
            "observed_empty_selected_baskets": int(
                ((np.diff(B.indptr) == 0) & keep).sum()
            ),
            "max_len": 3,
            "overall_itemsets": len(items["Apriori"]),
            "overall_rules": len(overall),
            "subgroup_rules": len(allrules),
            "interpretation": "Exploratory within fixed 719-term baseline. Empty observed baskets stay in denominator; missing-source jobs excluded. All support/confidence/lift are descriptive, not causal or significance tests.",
        },
        OUT / "association_summary.json",
    )
    plt.figure(figsize=(6, 4))
    plt.scatter(
        overall.support,
        overall.confidence,
        c=overall.lift,
        cmap="viridis",
        alpha=0.65,
        s=20,
    )
    plt.xlabel("Support")
    plt.ylabel("Confidence")
    plt.colorbar(label="Lift")
    fig("overall_rule_strength")


def network():
    import networkx as nx

    B, X, r, c, l = load()
    W = (B.astype(np.int64).T @ B.astype(np.int64)).tocsr()
    W.setdiag(0)
    W.eliminate_zeros()
    freq = np.asarray(B.sum(axis=0)).ravel()
    strength = np.asarray(W.sum(axis=1)).ravel()
    check(W.max() > 255, "Co-occurrence uses int64 without uint8 overflow")
    check((W != W.T).nnz == 0, "Symmetric co-occurrence graph")
    G = nx.from_scipy_sparse_array(W)
    pr = nx.pagerank(G, alpha=0.85, tol=1e-12, max_iter=1000, weight="weight")
    # HITS power iteration, symmetric adjacency implies no directional distinction.
    A = W.astype(float)
    h = np.ones(len(c))
    h /= np.linalg.norm(h)
    for iteration in range(10000):
        a = A.T @ h
        a /= np.linalg.norm(a)
        new = A @ a
        new /= np.linalg.norm(new)
        if np.linalg.norm(new - h) < 1e-12:
            h = new
            break
        h = new
    else:
        raise RuntimeError("HITS failed to converge")
    a = A.T @ h
    a /= a.sum()
    h /= h.sum()
    communities = sorted(
        nx.community.louvain_communities(G, weight="weight", resolution=1.0, seed=4073),
        key=lambda v: (-len(v), min(v)),
    )
    groups = np.empty(len(c), dtype=int)
    for group_id, members in enumerate(communities):
        groups[list(members)] = group_id
    participation = np.zeros(len(c))
    for j in range(len(communities)):
        w = np.asarray(W[:, groups == j].sum(axis=1)).ravel()
        participation += (
            np.divide(
                w, strength, out=np.zeros_like(w, dtype=float), where=strength > 0
            )
        ) ** 2
    participation = 1 - participation
    participation[strength == 0] = 0
    tab = pd.DataFrame(
        {
            "skill": c.canonical_skill,
            "frequency": freq,
            "weighted_degree": strength,
            "pagerank": [pr[i] for i in range(len(c))],
            "hits_hub": h,
            "hits_authority": a,
            "skill_group": groups,
            "bridge_participation": participation,
        }
    )
    for name in ["frequency", "pagerank", "hits_authority", "bridge_participation"]:
        tab[name + "_rank"] = tab[name].rank(method="min", ascending=False).astype(int)
    csv(tab.sort_values("pagerank", ascending=False), "skill_network_scores")
    csv(
        tab.sort_values(["bridge_participation", "frequency"], ascending=False),
        "bridge_ranking",
    )
    top = (
        tab[tab.frequency >= 100]
        .sort_values(["bridge_participation", "frequency"], ascending=False)
        .head(15)
    )
    csv(top, "bridge_cases")
    edges = sparse.triu(W, k=1).tocoo()
    csv(
        pd.DataFrame(
            {
                "skill_a": c.canonical_skill.to_numpy()[edges.row],
                "skill_b": c.canonical_skill.to_numpy()[edges.col],
                "cooccurrence": edges.data,
            }
        ),
        "skill_network_edges",
    )
    grouptop = (
        tab.sort_values("frequency", ascending=False).groupby("skill_group").head(15)
    )
    csv(grouptop, "skill_group_profiles")
    contributions = []
    for ix in top.index:
        for g in range(len(communities)):
            js = np.flatnonzero(groups == g)
            weights = W[ix, js].toarray().ravel()
            order = np.argsort(-weights)[:3]
            contributions.append(
                {
                    "skill": c.canonical_skill[ix],
                    "group": g,
                    "strength_to_group": int(weights.sum()),
                    "strength_share": float(weights.sum() / strength[ix]),
                    "strongest_neighbors": "; ".join(
                        f"{c.canonical_skill.iloc[js[j]]} ({int(weights[j])})"
                        for j in order
                        if weights[j] > 0
                    ),
                }
            )
    csv(pd.DataFrame(contributions), "bridge_group_evidence")
    check(abs(sum(pr.values()) - 1) < 1e-10, "PageRank probability sums to one")
    check(np.max(np.abs(h - a)) < 1e-8, "Symmetric HITS hub/authority equivalence")
    result = {
        "nodes": len(c),
        "edges": G.number_of_edges(),
        "connected_components": nx.number_connected_components(G),
        "pagerank_frequency_spearman": spearmanr(tab.frequency, tab.pagerank).statistic,
        "hits_frequency_spearman": spearmanr(
            tab.frequency, tab.hits_authority
        ).statistic,
        "pagerank_strength_spearman": spearmanr(
            tab.weighted_degree, tab.pagerank
        ).statistic,
        "top12_overlap_frequency_pagerank": len(
            set(tab.nlargest(12, "frequency").skill)
            & set(tab.nlargest(12, "pagerank").skill)
        ),
        "hits_max_hub_authority_difference": float(np.max(abs(h - a))),
        "group_sizes": Counter(map(int, groups)),
        "hits_iterations": iteration + 1,
        "louvain_modularity": nx.community.modularity(G, communities, weight="weight"),
        "bridge_definition": "1 - sum_g(strength to group g / total strength)^2. Skill groups from weighted Louvain, resolution=1.0, seed=4073, as the outline supplementary method. Interpret only with group profiles and absolute strength.",
    }
    dump(result, OUT / "network_summary.json")
    plt.figure(figsize=(6, 4))
    plt.scatter(freq, tab.pagerank, s=15, alpha=0.5)
    plt.xscale("log")
    plt.yscale("log")
    plt.xlabel("Job frequency")
    plt.ylabel("Weighted PageRank")
    plt.title(f"Spearman rho = {result['pagerank_frequency_spearman']:.3f}")
    fig("pagerank_vs_frequency")
    nodes = list(tab.nlargest(30, "pagerank").index)
    H = G.subgraph(nodes).copy()
    pos = nx.circular_layout(sorted(H, key=lambda i: (groups[i], i)))
    plt.figure(figsize=(12, 8))
    nx.draw_networkx_nodes(
        H,
        pos,
        node_size=[120 + tab.loc[i, "frequency"] / 10 for i in H],
        node_color=[plt.get_cmap("tab10")(int(groups[i])) for i in H],
        alpha=0.85,
    )
    visible = [(u, v) for u, v, d in H.edges(data=True) if d["weight"] >= 200]
    nx.draw_networkx_edges(
        H,
        pos,
        edgelist=visible,
        alpha=0.18,
        width=[H[u][v]["weight"] / 700 for u, v in visible],
    )
    for i, (xx, yy) in pos.items():
        plt.text(
            xx * 1.10,
            yy * 1.10,
            c.canonical_skill[i],
            fontsize=9,
            ha="left" if xx > 0.1 else ("right" if xx < -0.1 else "center"),
            va="center",
        )
    plt.xlim(-1.65, 1.65)
    plt.ylim(-1.25, 1.25)
    from matplotlib.lines import Line2D

    plt.legend(
        handles=[
            Line2D(
                [0],
                [0],
                marker="o",
                linestyle="",
                color=plt.get_cmap("tab10")(int(g)),
                label=f"Group {g}",
            )
            for g in sorted(set(groups[i] for i in H))
        ],
        loc="upper left",
        frameon=False,
    )
    plt.axis("off")
    plt.title(
        "Top 30 PageRank skills; displayed edges co-occur in >=200 jobs\nScores use the complete graph; colors show Louvain groups"
    )
    fig("skill_network")


def duplicate_groups(rows):
    summaries = (
        pd.read_csv(ROOT / "data/raw/job_summary.csv", keep_default_na=False)
        .set_index("job_link")
        .loc[rows.job_link]
        .job_summary.to_numpy()
    )
    parent = np.arange(len(rows))

    def root(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        a, b = root(a), root(b)
        if a != b:
            parent[max(a, b)] = min(a, b)

    seen = {}
    ids = {}
    hashes = []
    for i, (link, s) in enumerate(zip(rows.job_link, summaries)):
        digest = hashlib.sha256(s.encode("utf8")).hexdigest() if s else ""
        hashes.append(digest)
        if digest:
            if digest in seen:
                union(i, seen[digest])
            else:
                seen[digest] = i
        found = re.search(r"(\d+)(?:\?.*)?$", link)
        if found:
            id_ = found.group(1)
            if id_ in ids:
                union(i, ids[id_])
            else:
                ids[id_] = i
    groups = np.array([root(i) for i in range(len(rows))])
    return groups, summaries, hashes


def classification():
    B, X, r, c, l = load()
    tx = transactions(r)
    groups, summaries, hashes = duplicate_groups(r)
    eligible = (
        l.classification_status.eq("classified").to_numpy()
        & ~r.skills_missing.to_numpy()
    )
    ix = np.flatnonzero(eligible)
    y = l.job_category.to_numpy()[ix]
    g = groups[ix]
    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=4073)
    train, test = next(outer.split(ix, y, g))
    tridx, teidx = ix[train], ix[test]
    check(
        not (set(groups[tridx]) & set(groups[teidx])),
        "No exact-summary/numeric-ID connected group crosses holdout",
    )
    split = r[["row_index", "job_link", "skills_missing"]].copy()
    split["group_id"] = groups
    split["summary_sha256"] = hashes
    split["job_category"] = l.job_category
    split["split"] = "excluded_unclassified_or_ambiguous"
    split.loc[r.skills_missing, "split"] = "excluded_missing_skills"
    split.loc[tridx, "split"] = "train"
    split.loc[teidx, "split"] = "test"
    csv(split, "split_manifest")
    pd.crosstab(split.job_category, split.split).to_csv(OUT / "class_split_counts.csv")

    def features(fitids, otherids):
        counts = Counter(s for i in fitids for s in tx[i])
        vocab = sorted(s for s, n in counts.items() if n >= 50)
        vec = DictVectorizer(sparse=True)
        train = vec.fit_transform(
            [{s: 1 for s in tx[i] if s in counts and counts[s] >= 50} for i in fitids]
        )
        other = vec.transform(
            [{s: 1 for s in tx[i] if s in vec.vocabulary_} for i in otherids]
        )
        check(
            set(vec.get_feature_names_out()) == set(vocab),
            "Vocabulary learned exclusively from current training partition",
        )
        tf = TfidfTransformer()
        train = tf.fit_transform(train)
        other = tf.transform(other)
        return train, other, vec, tf, counts

    specs = {
        "DecisionTree": [
            {"max_depth": d, "min_samples_leaf": 5} for d in [10, 20, None]
        ],
        "MultinomialNB": [{"alpha": a} for a in [0.1, 1, 10]],
        "KNN": [{"n_neighbors": k, "weights": "distance"} for k in [5, 15, 31]],
    }

    def model(name, params):
        if name == "DecisionTree":
            return DecisionTreeClassifier(random_state=4073, **params)
        if name == "MultinomialNB":
            return MultinomialNB(**params)
        return KNeighborsClassifier(
            metric="cosine", algorithm="brute", n_jobs=1, **params
        )

    folds = list(
        StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=17).split(
            tridx, l.job_category.to_numpy()[tridx], groups[tridx]
        )
    )
    cv = []
    for fold, (a, b) in enumerate(folds):
        ai, bi = tridx[a], tridx[b]
        check(
            not (set(groups[ai]) & set(groups[bi])),
            "No duplicate group crosses CV fold " + str(fold),
        )
        Ta, Tb, vec, tf, cnt = features(ai, bi)
        dump(
            {
                "fit_rows": ai.tolist(),
                "validation_rows": bi.tolist(),
                "vocabulary": vec.get_feature_names_out().tolist(),
                "idf": tf.idf_.tolist(),
            },
            OUT / f"cv_fold_{fold}_features.json",
        )
        for name, grid in specs.items():
            for params in grid:
                t = time.perf_counter()
                m = model(name, params)
                m.fit(Ta, l.job_category.to_numpy()[ai])
                pred = m.predict(Tb)
                cv.append(
                    {
                        "model": name,
                        "params": json.dumps(params, sort_keys=True),
                        "fold": fold,
                        "macro_f1": f1_score(
                            l.job_category.to_numpy()[bi], pred, average="macro"
                        ),
                        "vocabulary_size": Ta.shape[1],
                        "seconds": time.perf_counter() - t,
                    }
                )
        print("CLASSIFICATION CV", fold, Ta.shape, flush=True)
    cv = pd.DataFrame(cv)
    csv(cv, "cross_validation_runs")
    means = cv.groupby(["model", "params"]).macro_f1.agg(["mean", "std"]).reset_index()
    csv(means, "cross_validation_summary")
    Ta, Tb, vec, tf, cnt = features(tridx, teidx)
    csv(
        pd.DataFrame(
            {
                "skill": vec.get_feature_names_out(),
                "training_df": [cnt[s] for s in vec.get_feature_names_out()],
                "training_idf": tf.idf_,
            }
        ),
        "training_vocabulary",
    )
    metrics = []
    classreports = []
    predictions = l.iloc[teidx][["job_link", "job_title", "job_category"]].copy()
    predictions.insert(0, "row_index", teidx)
    predictions["zero_in_training_vocabulary"] = np.diff(Tb.indptr) == 0
    classes = np.sort(np.unique(y))
    choices = {}
    for name in specs:
        best = (
            means[means.model == name]
            .sort_values(["mean", "params"], ascending=[False, True])
            .iloc[0]
        )
        params = json.loads(best.params)
        choices[name] = params
        t = time.perf_counter()
        m = model(name, params)
        m.fit(Ta, l.job_category.to_numpy()[tridx])
        pred = m.predict(Tb)
        truth = l.job_category.to_numpy()[teidx]
        metrics.append(
            {
                "model": name,
                "cv_macro_f1": best["mean"],
                "accuracy": accuracy_score(truth, pred),
                "macro_f1": f1_score(truth, pred, average="macro"),
                "balanced_accuracy": balanced_accuracy_score(truth, pred),
                "fit_predict_seconds": time.perf_counter() - t,
            }
        )
        predictions[name] = pred
        report = classification_report(
            truth, pred, labels=classes, output_dict=True, zero_division=0
        )
        for cls in classes:
            classreports.append({"model": name, "category": cls, **report[cls]})
        cm = confusion_matrix(truth, pred, labels=classes)
        pd.DataFrame(cm, index=classes, columns=classes).to_csv(
            OUT / (name + "_confusion.csv")
        )
        plt.figure(figsize=(6.2, 5))
        plt.imshow(cm, cmap="Blues")
        plt.xticks(range(5), classes, rotation=35, ha="right", fontsize=8)
        plt.yticks(range(5), classes, fontsize=8)
        for i in range(5):
            for j in range(5):
                plt.text(
                    j,
                    i,
                    str(cm[i, j]),
                    ha="center",
                    va="center",
                    color="white" if cm[i, j] > cm.max() / 2 else "black",
                )
        plt.xlabel("Predicted title-rule category")
        plt.ylabel("Observed title-rule category")
        plt.title(name)
        fig(name + "_confusion")
        if name == "DecisionTree":
            csv(
                pd.DataFrame(
                    {
                        "skill": vec.get_feature_names_out(),
                        "importance": m.feature_importances_,
                    }
                ).sort_values("importance", ascending=False),
                "tree_feature_importance",
            )
    csv(pd.DataFrame(metrics), "test_metrics")
    csv(pd.DataFrame(classreports), "per_class_metrics")
    csv(predictions, "test_predictions")
    chosen = (
        pd.DataFrame(metrics)
        .sort_values(["cv_macro_f1", "model"], ascending=[False, True])
        .iloc[0]
        .model
    )
    errors = predictions[predictions[chosen] != predictions.job_category].copy()
    errors["selected_model"] = chosen
    errors["skills"] = errors.row_index.map(lambda i: "; ".join(tx[i]))
    errors["summary_excerpt"] = errors.row_index.map(
        lambda i: re.sub(r"\s+", " ", summaries[i])[:500]
    )
    csv(errors, "misclassified_jobs")
    # Majority reference uses training labels only; not a fourth tuned model.
    majority = pd.Series(l.job_category.to_numpy()[tridx]).mode().iloc[0]
    baseline = np.full(len(teidx), majority)
    dump(
        {
            "eligible_jobs": len(ix),
            "train_jobs": len(tridx),
            "test_jobs": len(teidx),
            "train_groups": len(np.unique(groups[tridx])),
            "test_groups": len(np.unique(groups[teidx])),
            "feature_count": Ta.shape[1],
            "train_zero_vectors": int((np.diff(Ta.indptr) == 0).sum()),
            "test_zero_vectors": int((np.diff(Tb.indptr) == 0).sum()),
            "selected_by_cv": chosen,
            "parameters": choices,
            "majority_reference": {
                "category": majority,
                "accuracy": accuracy_score(l.job_category.to_numpy()[teidx], baseline),
                "macro_f1": f1_score(
                    l.job_category.to_numpy()[teidx], baseline, average="macro"
                ),
            },
            "labels_are": "Heuristic title-derived proxies, not validated occupational ground truth",
            "split_method": "First fold of fixed-seed five-fold StratifiedGroupKFold; approximately 80/20. Inner 3-fold grouped CV; training-only vocabulary >=50 jobs and IDF refit in every fold.",
        },
        OUT / "classification_summary.json",
    )


def outliers():
    B, X, r, c, l = load()
    valid = np.flatnonzero(np.diff(B.indptr) > 0)
    Z = X[valid]
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        model = LocalOutlierFactor(
            n_neighbors=20,
            metric="cosine",
            algorithm="brute",
            n_jobs=1,
            contamination="auto",
        ).fit(Z)
    scores = -model.negative_outlier_factor_
    groups, summaries, hashes = duplicate_groups(r)
    mult = Counter(hashes)
    result = r[["row_index", "job_link", "skills_missing"]].copy()
    result["lof_score"] = np.nan
    result.loc[valid, "lof_score"] = scores
    result["status"] = np.where(
        np.diff(B.indptr) > 0,
        "scored",
        np.where(r.skills_missing, "missing_source_skills", "no_selected_skills"),
    )
    result["job_title"] = l.job_title
    result["job_category"] = l.job_category
    result["selected_skill_count"] = np.diff(B.indptr)
    result["summary_duplicate_count"] = [mult[h] for h in hashes]
    csv(result, "lof_all_jobs")
    top = result.loc[valid].nlargest(30, "lof_score").copy()
    top["selected_skills"] = top.row_index.map(
        lambda i: "; ".join(c.canonical_skill.iloc[B[i].indices])
    )
    top["summary_excerpt"] = top.row_index.map(
        lambda i: re.sub(r"\s+", " ", summaries[i])[:650]
    )
    top["review_status"] = "AI-assisted exploratory case review; no human ground truth"
    csv(top, "lof_top30_cases")
    # Document duplicate feature vectors: ties can make local reachability density extreme.
    signatures = [tuple(Z[i].indices) for i in range(len(valid))]
    counts = Counter(signatures)
    top["identical_selected_vector_count"] = [
        counts[signatures[np.searchsorted(valid, i)]] for i in top.row_index
    ]
    csv(top, "lof_top30_cases")
    dump(
        {
            "n_scored": len(valid),
            "excluded_zero_vectors": len(r) - len(valid),
            "n_neighbors": 20,
            "metric": "cosine",
            "score_quantiles": {
                str(q): float(np.quantile(scores, q))
                for q in [0, 0.5, 0.9, 0.95, 0.99, 1]
            },
            "distinct_selected_vectors": len(counts),
            "rows_in_repeated_vectors": sum(v for v in counts.values() if v > 1),
            "warnings": [str(w.message) for w in caught],
            "interpretation": "LOF is a density anomaly score; not probability, job relevance, or an automatic deletion rule. Exact duplicates and fixed-k tie handling can strongly affect scores. No accuracy reported.",
        },
        OUT / "lof_summary.json",
    )
    check(np.isfinite(scores).all(), "Finite LOF scores")
    check(result.lof_score.isna().sum() == 148, "LOF preserves zero-vector mappings")
    plt.figure(figsize=(6, 3.5))
    plt.hist(np.log10(np.maximum(scores, 1e-12)), bins=50, color="#234c72")
    plt.xlabel("log10(LOF score)")
    plt.ylabel("Jobs")
    plt.title("LOF score distribution; inspect duplicates before interpretation")
    fig("lof_distribution")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--project-root", type=Path, default=Path(__file__).resolve().parents[1]
    )
    ap.add_argument(
        "--output-root", type=Path, default=Path(__file__).resolve().parent / "results"
    )
    ap.add_argument(
        "--stage",
        choices=[
            "input",
            "clustering",
            "association",
            "network",
            "classification",
            "outliers",
        ],
        required=True,
    )
    args = ap.parse_args()
    ROOT = args.project_root.resolve()
    BASE = args.output_root.resolve()
    OUT = BASE / args.stage
    if (OUT / "COMPLETE.json").exists():
        raise SystemExit(
            "Completed stage already exists; use a new --output-root to preserve results."
        )
    OUT.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    source_hash = sha(__file__)
    before = {
        str(f.relative_to(ROOT)): sha(f)
        for d in ["data", "scripts", "outputs"]
        for f in (ROOT / d).rglob("*")
        if f.is_file()
    }
    try:
        with threadpool_limits(limits=1):
            globals()[{"input": "input_stage"}.get(args.stage, args.stage)]()
        after = {s: sha(ROOT / s) for s in before}
        check(before == after, "All accessed Part01/02 input files unchanged")
        dump(CHECKS, OUT / "checks.json")
        dump(
            {
                "stage": args.stage,
                "status": "PASS",
                "seconds": time.perf_counter() - start,
                "checks": len(CHECKS),
                "script_sha256": source_hash,
            },
            OUT / "COMPLETE.json",
        )
        print("COMPLETE", args.stage, round(time.perf_counter() - start, 2), flush=True)
    except Exception:
        dump(CHECKS, OUT / "checks.json")
        raise
