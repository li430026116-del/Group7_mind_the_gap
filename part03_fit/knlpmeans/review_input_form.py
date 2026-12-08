"""复核已有真实配对实验；不加载模型、不读盲评文件、不代替人工评价。"""

import argparse
from importlib.metadata import version
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse, stats
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score, silhouette_score
from sklearn.metrics.pairwise import cosine_distances
from threadpoolctl import threadpool_limits

from .data import group_subsample, sha256
from .paired import PROTOCOL, write_json, write_table
from .paired_reporting import matched_clusters, paired_contrasts
from .reporting import METRICS
from .run import ROOT
from .text_inputs import load_paired_jobs, skill_matcher, text_hash


def equal(actual, expected, name):
    """跨包版本仅容许浮点舍入误差。"""
    np.testing.assert_allclose(actual, expected, rtol=1e-7, atol=1e-9, err_msg=name)


def json_lines(path):
    """仅读取显式指定的模型审计中间件。"""
    with path.open(encoding="utf-8") as stream:
        return [json.loads(line) for line in stream]


def check_vectors(path):
    """分块检查大矩阵有限、非零和L2归一化，不把句子矩阵全读入内存。"""
    x = np.load(path, mmap_mode="r")
    error = 0.0
    for start in range(0, len(x), 2048):
        block = x[start:start + 2048]
        assert np.isfinite(block).all(), path
        error = max(error, float(np.max(np.abs(np.linalg.norm(block, axis=1) - 1))))
    assert error < 1e-5, (path, error)
    return {"shape": list(x.shape), "maximum_norm_error": error}


def interval(values):
    """沿用固定2000次配对种子bootstrap，并提供配对t区间作敏感性检查。"""
    values = np.asarray(values, dtype=float)
    samples = np.random.default_rng(42).choice(values, (2000, len(values)), replace=True).mean(axis=1)
    low, high = np.quantile(samples, [.025, .975])
    mean = float(values.mean())
    half = stats.t.ppf(.975, len(values) - 1) * stats.sem(values)
    return {"delta": mean, "bootstrap_low": float(low), "bootstrap_high": float(high),
            "paired_t_low": mean - half, "paired_t_high": mean + half,
            "positive_seeds": int((values > 0).sum()), "seeds_n": len(values)}


def stability_interval(frame, value):
    """删一次运行及其所有边，用U统计量jackknife-t处理十个相关配对。"""
    seeds = sorted(set(frame["first"]) | set(frame["second"]))
    n = len(seeds)
    estimate = frame[value].mean()
    deleted = np.array([frame.loc[frame["first"].ne(s) & frame["second"].ne(s), value].mean() for s in seeds])
    se = np.sqrt((n - 1) / n * np.square(deleted - deleted.mean()).sum())
    half = stats.t.ppf(.975, n - 1) * se
    return {"mean": float(estimate), "jackknife_t_low": float(estimate - half),
            "jackknife_t_high": float(estimate + half), "leave_one_run_out_low": float(deleted.min()),
            "leave_one_run_out_high": float(deleted.max()), "independent_runs": n, "related_pairs": len(frame)}


def audit(output):
    """核验完整性与可复算性，再输出定量区间；不重写原始运行结果。"""
    meta = json.loads((output / "run_metadata.json").read_text(encoding="utf-8"))
    assert meta["status"] == "complete" and not meta["smoke_only"]
    assert meta["encoder"]["backend"] == "sentence-transformers" and not meta["encoder"]["smoke_only"]
    assert meta["arguments"]["limit"] is None
    assert meta["arguments"]["revision"] == meta["encoder"]["pinned_revision"] == meta["protocol"]["revision"]
    assert len(meta["protocol"]["revision"]) == 40
    assert meta["protocol"] == json.loads(PROTOCOL.read_text(encoding="utf-8"))
    assert meta["protocol_sha256"] == sha256(PROTOCOL)
    for key in ("k", "seeds", "iterations", "summary_every", "summary_sentences", "max_length", "prompt", "sample_fraction", "silhouette_sample"):
        assert meta["arguments"][key] == meta["protocol"][key], key
    assert not meta["tracked_dirty_files"]
    for name, fingerprint in meta["code_sha256"].items():
        path = Path(__file__).with_name(name)
        assert sha256(path) == fingerprint, name
    manifest = json.loads((output / "artifact_manifest.json").read_text(encoding="utf-8"))
    checked, skipped = [], []
    for item in manifest:
        # 不打开任何blind_*文件，包括哈希读取；它们不是本次数值审计的依据。
        if Path(item["path"]).name.startswith("blind_"):
            skipped.append(item["path"])
            continue
        path = output / item["path"]
        assert path.is_file() and path.stat().st_size == item["bytes"] and sha256(path) == item["sha256"], item["path"]
        checked.append(item["path"])
    print(f"Verified {len(checked)} artifact hashes; skipped {len(skipped)} blind files", flush=True)
    skills, descriptions = load_paired_jobs(ROOT)
    for name, fingerprint in meta["audit"]["inputs"].items():
        assert sha256(ROOT / name) == fingerprint["sha256"], name
    cohorts = pd.read_csv(output / "cohorts.csv")
    sampling = pd.read_csv(output / "sampling.csv")
    ids = skills.rows.row_index.to_numpy()
    positions = {int(row): pos for pos, row in enumerate(ids)}
    seeds = meta["arguments"]["seeds"]
    expected_rows = {}
    for cohort, dedup in (("deduplicated", True), ("full", False)):
        data = skills.cohort(dedup)
        rows = data.rows.row_index.to_numpy()
        expected_rows[cohort] = rows
        assert len(rows) == meta["cohorts"][cohort]
        actual = cohorts[cohorts.cohort.eq(cohort)]
        np.testing.assert_array_equal(actual.row_index, rows)
        assert actual.job_link.tolist() == data.rows.job_link.tolist()
        assert actual.summary_group_id.tolist() == data.rows.summary_group_id.tolist()
        selected = np.random.default_rng(42).choice(len(rows), 1000, replace=False)
        actual_sample = sampling[sampling.cohort.eq(cohort) & sampling.type.eq("silhouette")].sort_values("position")
        np.testing.assert_array_equal(actual_sample.row_index, rows[selected])
        for seed in seeds:
            expected = rows[group_subsample(data.rows, .8, seed)]
            actual_sample = sampling[sampling.cohort.eq(cohort) & sampling.type.eq("group_subsample") & sampling.seed.eq(seed)].sort_values("position")
            np.testing.assert_array_equal(actual_sample.row_index, expected)
    audit_record = {"status": "passed", "run": str(output.relative_to(ROOT)), "only_real_embeddings": True,
                    "review_script_sha256": sha256(Path(__file__)),
                    "review_package_versions": {name: version(name) for name in ("numpy", "pandas", "scipy", "scikit-learn")},
                    "artifact_files_verified": len(checked), "blind_files_not_opened": skipped,
                    "model_revision": meta["encoder"]["pinned_revision"], "resolved_revision": meta["encoder"]["resolved_revision"],
                    "git_commit": meta["git_commit"], "cohorts": meta["cohorts"], "forms": {}}
    results, intervals, stability_rows, mechanisms = {}, [], [], []
    for form, original in (("skills", skills), ("descriptions", descriptions)):
        base = output / form
        metrics = pd.read_csv(base / "metrics.csv")
        assignments = pd.read_csv(base / "assignments.csv")
        subs = pd.read_csv(base / "subsample_assignments.csv")
        summaries = pd.read_csv(base / "summaries.csv")
        traces = pd.read_csv(base / "iteration_trace.csv")
        stability = pd.read_csv(base / "stability.csv")
        history = json.loads((base / "summary_history.json").read_text(encoding="utf-8"))
        assert len(metrics) == 30 and len(summaries) == 240 and len(traces) == 7200 and len(stability) == 120 and len(history) == 800
        assert not metrics.duplicated(["cohort", "method", "seed"]).any()
        assert not summaries.duplicated(["cohort", "method", "seed", "cluster"]).any()
        assert not traces.duplicated(["cohort", "method", "seed", "run_kind", "step"]).any()
        for frame in (metrics, stability, traces):
            assert np.isfinite(frame.select_dtypes(include=np.number).to_numpy()).all()
        x = np.load(base / "artifacts/document_embeddings.npy", mmap_mode="r")
        vector_audits = {path.name: check_vectors(path) for path in (base / "artifacts").glob("*.npy")}
        assert x.shape == (len(ids), 1024)
        docs = json_lines(base / "artifacts/documents.jsonl")
        assert [d["row_index"] for d in docs] == ids.tolist()
        assert tuple(d["text"] for d in docs) == original.texts
        assert all(d["text"] == d["effective_text"] for d in docs)
        lengths = pd.read_csv(base / "length_audit.csv")
        assert len(lengths) == len(ids) and not lengths.truncated.any() and lengths.effective_tokens.max() <= 4096
        assert lengths.text_sha256.tolist() == [text_hash(d["text"]) for d in docs]
        tfidf = sparse.load_npz(base / "artifacts/tfidf.npz").tocsr()
        assert tfidf.shape[0] == len(ids) and np.isfinite(tfidf.data).all()
        if form == "skills":
            assert (tfidf != skills.tfidf).nnz == 0
        encoded_texts = json_lines(base / "artifacts/encoded_texts.jsonl")
        encoded_vectors = np.load(base / "artifacts/encoded_vectors.npy", mmap_mode="r")
        assert [r["vector_index"] for r in encoded_texts] == list(range(len(encoded_vectors)))
        encoded = {r["text"]: r["vector_index"] for r in encoded_texts}
        for start in range(0, len(docs), 1024):
            rows = [encoded[d["effective_text"]] for d in docs[start:start + 1024]]
            equal(encoded_vectors[rows], x[start:start + 1024], "document cache")
        history_keys = set()
        for h in history:
            identity = (h["cohort"], h["seed"], h["run_kind"], h["step"], h["cluster"])
            assert identity not in history_keys
            history_keys.add(identity)
            assert h["method"] == "knlpmeans" and h["step"] in (20, 40, 60, 80, 100)
            assert h["text"] in encoded
            if form == "descriptions":
                pieces = [docs[positions[i]]["text"][a:b] for i, (a, b) in zip(h["source_row_indices"], h["source_spans"])]
            else:
                pieces = [docs[positions[i]]["text"] for i in h["source_row_indices"]]
            assert h["text"] == " ".join(pieces) and len(set(pieces)) == len(pieces)
            assert set(h["source_row_indices"]).issubset(expected_rows[h["cohort"]])
            if h["run_kind"] == "group_subsample":
                allowed = sampling[sampling.cohort.eq(h["cohort"]) & sampling.type.eq("group_subsample") & sampling.seed.eq(h["seed"])].row_index
                assert set(h["source_row_indices"]).issubset(set(allowed))
        matcher = skill_matcher(skills.vocabulary)
        for cohort, rows in expected_rows.items():
            pos = np.array([positions[int(i)] for i in rows])
            data = original.take(pos)
            sample_ids = sampling[sampling.cohort.eq(cohort) & sampling.type.eq("silhouette")].sort_values("position").row_index.to_numpy()
            sample_global = np.array([positions[int(i)] for i in sample_ids])
            distances = {"silhouette_embedding_cosine": cosine_distances(x[sample_global]),
                         "silhouette_tfidf_cosine": cosine_distances(tfidf[sample_global]),
                         "silhouette_skill_anchor_cosine": cosine_distances(skills.tfidf[sample_global])}
            for distance in distances.values():
                np.fill_diagonal(distance, 0)
            binary = data.binary
            counts = np.asarray(binary.sum(axis=0)).ravel()
            label_mask = data.rows.classification_status.eq("classified").to_numpy()
            for (method, seed), record in metrics[metrics.cohort.eq(cohort)].groupby(["method", "seed"]):
                assert len(record) == 1
                record = record.iloc[0]
                group = assignments[assignments.cohort.eq(cohort) & assignments.method.eq(method) & assignments.seed.eq(seed)]
                np.testing.assert_array_equal(group.row_index, rows)
                labels = group.cluster.to_numpy()
                assert set(labels) == set(range(8))
                sample_labels = group.set_index("row_index").loc[sample_ids].cluster.to_numpy()
                for metric, distance in distances.items():
                    equal(silhouette_score(distance, sample_labels, metric="precomputed"), record[metric], metric)
                categories = data.rows.loc[label_mask, "job_category"].astype(str)
                equal(adjusted_rand_score(categories, labels[label_mask]), record.heuristic_ari, "ARI")
                equal(normalized_mutual_info_score(categories, labels[label_mask]), record.heuristic_nmi, "NMI")
                assert record.n == len(rows) and record.classified_n == label_mask.sum() and record.sample_n == 1000
                sizes = np.bincount(labels, minlength=8)
                assert record.min_cluster_size == sizes.min() and record.max_cluster_size == sizes.max()
                selected = summaries[summaries.cohort.eq(cohort) & summaries.method.eq(method) & summaries.seed.eq(seed)]
                for summary in selected.itertuples():
                    sources, spans = json.loads(summary.source_row_indices), json.loads(summary.source_spans)
                    assert summary.size == sizes[summary.cluster] and 1 <= len(sources) <= 5
                    assert group.set_index("row_index").loc[sources].cluster.eq(summary.cluster).all()
                    if form == "descriptions":
                        assert len(spans) == len(sources)
                        pieces = [docs[positions[i]]["text"][a:b] for i, (a, b) in zip(sources, spans)]
                        skill_set = matcher(summary.summary)
                    else:
                        pieces = [docs[positions[i]]["text"] for i in sources]
                        skill_set = np.asarray(skills.binary[[positions[i] for i in sources]].sum(axis=0)).ravel() > 0
                    assert summary.summary == " ".join(pieces) and len(set(pieces)) == len(pieces)
                    assert summary.summary in encoded
                    cluster_rows = np.flatnonzero(labels == summary.cluster)
                    inside = np.asarray(binary[cluster_rows].sum(axis=0)).ravel()
                    weights = inside[skill_set]
                    coverage = np.mean(np.asarray(binary[cluster_rows][:, skill_set].sum(axis=1)).ravel() / np.asarray(binary[cluster_rows].sum(axis=1)).ravel())
                    lift = inside[skill_set] / len(cluster_rows) - (counts[skill_set] - inside[skill_set]) / (len(rows) - len(cluster_rows))
                    equal(coverage, summary.skill_coverage, "coverage")
                    equal(np.average(lift, weights=weights) if weights.sum() else 0, summary.skill_prevalence_difference, "prevalence")
                equal(selected.skill_coverage.mean(), record.mean_skill_coverage, "mean coverage")
                equal(selected.skill_prevalence_difference.mean(), record.mean_skill_prevalence_difference, "mean prevalence")
        for (cohort, method, seed, kind), trace in traces.groupby(["cohort", "method", "seed", "run_kind"]):
            np.testing.assert_array_equal(trace.step, np.arange(1, 121))
            assert trace.iloc[-1]["update"] == "mean"
            expected_steps = [20, 40, 60, 80, 100] if method == "knlpmeans" else []
            assert trace.loc[trace["update"].eq("summary"), "step"].tolist() == expected_steps
        for row in stability.itertuples():
            frame = assignments if row.type == "seed" else subs
            group = frame[frame.cohort.eq(row.cohort) & frame.method.eq(row.method)]
            left = group[group.seed.eq(row.first)].set_index("row_index").cluster
            right = group[group.seed.eq(row.second)].set_index("row_index").cluster
            common = left.index.intersection(right.index)
            assert len(common) == row.overlap_n
            equal(adjusted_rand_score(left.loc[common], right.loc[common]), row.ari, "stability ARI")
            equal(normalized_mutual_info_score(left.loc[common], right.loc[common]), row.nmi, "stability NMI")
        for (cohort, method, seed), group in subs.groupby(["cohort", "method", "seed"]):
            selected = sampling[sampling.cohort.eq(cohort) & sampling.type.eq("group_subsample") & sampling.seed.eq(seed)].sort_values("position")
            np.testing.assert_array_equal(group.row_index, selected.row_index)
        for (cohort, seed, kind), sub in traces[traces.method.isin(["knlpmeans", "embedding_kmeans"])].groupby(["cohort", "seed", "run_kind"]):
            first = sub[sub.method.eq("knlpmeans") & sub.step.lt(20)]
            second = sub[sub.method.eq("embedding_kmeans") & sub.step.lt(20)]
            equal(first.assignment_sse, second.assignment_sse, "first 19 updates SSE")
            equal(first.changed_rows, second.changed_rows, "first 19 updates changes")
        results[form] = {"metrics": metrics.to_dict("records"), "assignments": assignments.to_dict("records"), "summaries": summaries.to_dict("records")}
        for cohort in expected_rows:
            m = metrics[metrics.cohort.eq(cohort)].pivot(index="seed", columns="method")
            for metric in (*METRICS, "silhouette_skill_anchor_cosine", "fit_seconds", "fit_explain_evaluate_seconds"):
                a, b = m[metric]["knlpmeans"], m[metric]["embedding_kmeans"]
                intervals.append({"input_form": form, "cohort": cohort, "metric": metric,
                                  "baseline_mean": float(b.mean()), "knlpmeans_mean": float(a.mean()), **interval(a - b)})
            a, b = m.fit_seconds.knlpmeans.to_numpy(), m.fit_seconds.embedding_kmeans.to_numpy()
            indices = np.random.default_rng(42).integers(0, 5, size=(2000, 5))
            ratio = a[indices].mean(axis=1) / b[indices].mean(axis=1)
            intervals.append({"input_form": form, "cohort": cohort, "metric": "fit_ratio_of_means",
                              "baseline_mean": float(b.mean()), "knlpmeans_mean": float(a.mean()), "delta": float(a.mean() / b.mean()),
                              "bootstrap_low": float(np.quantile(ratio, .025)), "bootstrap_high": float(np.quantile(ratio, .975)), "seeds_n": 5})
            for kind in ("seed", "group_subsample"):
                s = stability[stability.cohort.eq(cohort) & stability.type.eq(kind)]
                joined = s[s.method.eq("knlpmeans")].merge(s[s.method.eq("embedding_kmeans")], on=["first", "second"], suffixes=("_k", "_b"), validate="one_to_one")
                joined["delta_ari"] = joined.ari_k - joined.ari_b
                for quantity, value in (("baseline", "ari_b"), ("knlpmeans", "ari_k"), ("delta", "delta_ari")):
                    stability_rows.append({"input_form": form, "cohort": cohort, "type": kind, "quantity": quantity, **stability_interval(joined, value)})
        final = traces[traces.step.eq(120) & traces.run_kind.eq("main")]
        for cohort in expected_rows:
            target = traces[traces.cohort.eq(cohort) & traces.method.eq("knlpmeans") & traces.run_kind.eq("main")]
            summary_steps = target[target["update"].eq("summary")]
            mechanisms.append({"input_form": form, "cohort": cohort,
                               "summary_changed_fraction_min": float(summary_steps.changed_rows.min() / len(expected_rows[cohort])),
                               "summary_changed_fraction_max": float(summary_steps.changed_rows.max() / len(expected_rows[cohort])),
                               "last_changed_rows_by_seed": target[target.step.eq(120)].changed_rows.tolist()})
        audit_record["forms"][form] = {"main_runs": len(metrics), "subsample_runs": subs.groupby(["cohort", "method", "seed"]).ngroups,
            "assignments": len(assignments), "subsample_assignments": len(subs), "summaries": len(summaries), "history": len(history),
            "iteration_rows": len(traces), "stability_pairs": len(stability), "vectors": vector_audits,
            "main_unsettled_runs": final[final.changed_rows.gt(0)][["cohort", "method", "seed", "changed_rows"]].to_dict("records"),
            "all_empty_cluster_repairs": int(traces.empty_repairs.sum()), "truncated_documents": int(lengths.truncated.sum()),
            "tfidf_zero_row_indices": ids[tfidf.getnnz(axis=1) == 0].tolist()}
        print(f"Verified {form}: all quality metrics, assignments, stability, grounded summaries and schedules", flush=True)
    raw, aggregate = paired_contrasts(results)
    for filename, records, keys, values in (
        ("input_form_seed_deltas.csv", raw, ["contrast", "cohort", "seed", "baseline", "metric"], ["delta"]),
        ("input_form_deltas.csv", aggregate, ["contrast", "cohort", "baseline", "metric"], ["mean_delta", "bootstrap_low", "bootstrap_high"])):
        actual = pd.DataFrame(records).set_index(keys).sort_index()
        saved = pd.read_csv(output / filename).set_index(keys).sort_index()
        assert actual.index.equals(saved.index)
        equal(actual[values], saved[values], filename)
    matches = pd.DataFrame([r for form, result in results.items() for r in matched_clusters(result, form)])
    keys = ["input_form", "cohort", "seed", "baseline", "knlpmeans_cluster"]
    saved = pd.read_csv(output / "matched_clusters.csv").set_index(keys).sort_index()
    calculated = matches.set_index(keys).sort_index()
    pd.testing.assert_frame_equal(calculated, saved, check_dtype=False, rtol=1e-7, atol=1e-9)
    audit_record["mechanisms"] = mechanisms
    audit_record["checks"] = ["artifact and input hashes", "source code and frozen protocol", "paired cohorts and duplicate-group sampling",
                               "all 60 main quality rows recomputed from saved vectors", "all 240 stability pairs recomputed from assignments",
                               "all final/historical summaries grounded; no qualitative scoring", "all traces and first 19 shared iterations",
                               "paired contrasts and cluster matching independently regenerated"]
    write_json(output / "quantitative_review_audit.json", audit_record)
    write_table(output, "quantitative_review_intervals", intervals,
                "仅真实Qwen结果。baseline=embedding_kmeans；delta=knlpmeans-baseline，fit_ratio_of_means 行例外为耗时均值比。五种子按相同种子配对，2000次bootstrap95%区间；另给配对t(4)敏感性区间。只刻画本次固定数据、样本、执行顺序的变化，不是岗位总体或硬件测速区间。fit_explain_evaluate含最终摘要编码和质量计算，受跨方法缓存影响。")
    write_table(output, "quantitative_review_stability", stability_rows,
                "每行一个输入、口径、扰动类型和量；delta=knlpmeans-embedding_kmeans平均ARI差。五次运行形成十个相关配对。删去一次运行及其全部相关配对，SE=sqrt(4/5*sum((删一均值-删一均值平均)^2))；95%近似区间=总体配对均值±t(4,0.975)*SE。小样本jackknife-t不稳定，不是总体保证；leave_one_run_out为敏感性范围而非置信区间。不将十对作独立观测bootstrap。")
    print(pd.DataFrame(intervals).to_string(index=False))
    print(pd.DataFrame(stability_rows).query("quantity == 'delta'").to_string(index=False))


def main():
    """命令行默认只检查本次真实实验目录。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/bonus/knlpmeans/qwen_input_form_k8")
    args = parser.parse_args()
    with threadpool_limits(limits=2):
        audit(args.output.resolve())


if __name__ == "__main__":
    main()
