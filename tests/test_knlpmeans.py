"""真实 Part 02 小子集上的离线回归；禁止测试尝试联网。"""

import json
from pathlib import Path
import socket
import sys

import numpy as np
import pandas as pd
import pytest
from scipy import sparse
from sklearn.cluster import KMeans, kmeans_plusplus
from sklearn.metrics import adjusted_rand_score

from part04_bonus.knlpmeans import data as data_module
from part04_bonus.knlpmeans.algorithm import assign, extract_summary, fit, means
from part04_bonus.knlpmeans.data import duplicate_components, group_subsample, load_jobs, sha256
from part04_bonus.knlpmeans.embedding import HashEncoder, MemoizedEncoder, SentenceTransformerEncoder
from part04_bonus.knlpmeans.evaluation import describe, pairwise_stability, quality
from part04_bonus.knlpmeans.reporting import aggregate
from part04_bonus.knlpmeans.run import ROOT, parser, run


@pytest.fixture(autouse=True)
def deny_network(monkeypatch):
    """任何实际网络连接均使测试失败，而非依赖模型已缓存。"""
    def fail(*args, **kwargs):
        raise AssertionError("Tests must run offline")
    monkeypatch.setattr(socket.socket, "connect", fail)
    monkeypatch.setattr(socket, "create_connection", fail)


@pytest.fixture(scope="module")
def jobs():
    """只读加载一次真实数据，计算只取小子集。"""
    return load_jobs(ROOT)


def test_real_data_contract_and_dedup(jobs):
    assert jobs.audit["input_rows"] == 12217
    assert jobs.audit["skills_missing_excluded"] == 5
    assert jobs.audit["other_zero_selected_skills_excluded"] == 143
    assert len(jobs.rows) == 12069
    assert jobs.binary.getnnz(axis=1).min() > 0
    main = jobs.cohort(True)
    assert len(main.rows) == 9548
    assert main.rows.summary_group_id.is_unique
    expected = jobs.rows.drop_duplicates("summary_group_id").row_index.tolist()
    assert main.rows.row_index.tolist() == expected
    for i in range(30):
        skills = [jobs.vocabulary[j] for j in sorted(jobs.binary[i].indices)]
        assert jobs.texts[i] == "Skills: " + "; ".join(skills) + "."
    assert "job_title" not in jobs.rows and "job_summary" not in jobs.rows


def test_mapping_disagreement_fails_before_filtering(monkeypatch):
    real_read = data_module.pd.read_csv

    def reordered(path, *args, **kwargs):
        result = real_read(path, *args, **kwargs)
        if Path(path).name == "job_category_labels.csv":
            result = result.iloc[::-1].reset_index(drop=True)
        return result

    monkeypatch.setattr(data_module.pd, "read_csv", reordered)
    with pytest.raises(ValueError, match="job_link mapping/order mismatch"):
        load_jobs(ROOT)


def test_manifest_detects_changed_input(monkeypatch):
    real_hash = data_module.sha256
    monkeypatch.setattr(data_module, "sha256", lambda path: "changed" if path.suffix == ".npz" else real_hash(path))
    with pytest.raises(ValueError, match="manifest mismatch"):
        data_module.verify_inputs(ROOT)


def test_duplicate_group_transitive_closure_and_real_sampling(jobs):
    rows = pd.DataFrame({"summary_group_id": ["a", "a", "b", "c"], "linkedin_job_id": ["1", "2", "2", "3"]})
    groups = duplicate_components(rows)
    assert groups[0] == groups[1] == groups[2]
    assert groups[3] != groups[0]
    indices = group_subsample(jobs.rows, 0.8, 42)
    assert len(indices) < len(jobs.rows)
    included = jobs.rows.iloc[indices].duplicate_group.unique()
    assert jobs.rows.duplicate_group.isin(included).sum() == len(indices)


@pytest.mark.parametrize("use_sparse", [True, False])
def test_plain_loop_agrees_with_sklearn(jobs, use_sparse):
    subset = jobs.cohort(True).take(np.arange(70))
    x = subset.tfidf if use_sparse else MemoizedEncoder(HashEncoder()).encode(subset.texts)
    init, _ = kmeans_plusplus(x, n_clusters=3, random_state=42)
    reference = KMeans(n_clusters=3, init=init, n_init=1, max_iter=60, tol=0, algorithm="lloyd").fit(x)
    actual = fit(x, 3, seed=42, iterations=60)
    assert adjusted_rand_score(reference.labels_, actual.labels) == pytest.approx(1.0)
    assert actual.trace[-1]["assignment_sse"] == pytest.approx(reference.inertia_)
    losses = [step["assignment_sse"] for step in actual.trace]
    assert np.max(np.diff(losses)) < 1e-8


def test_summary_embeddings_actually_change_the_next_assignment():
    # 手算可区分：强制文本摘要质心为两个端点，排除仅生成事后说明的假实现。
    x = np.array([[1., 0.], [.9, .1], [.1, .9], [0., 1.]])
    texts = ["Skills: " + str(i) for i in range(4)]

    class Spy:
        def __init__(self):
            self.calls = []

        def encode(self, summaries):
            self.calls.append(list(summaries))
            return np.array([[0., 1.], [1., 0.]])

    spy = Spy()
    result = fit(x, 2, seed=42, iterations=3, summary_every=2, texts=texts, encoder=spy, q=2)
    expected_labels, _, _, _ = assign(x, np.array([[0., 1.], [1., 0.]]))
    expected_means = means(x, expected_labels, 2)
    assert np.array_equal(result.labels, expected_labels)
    np.testing.assert_allclose(result.centers, expected_means)
    assert len(spy.calls) == 1
    assert [t["update"] for t in result.trace] == ["mean", "summary", "mean"]
    assert all(t["step"] == 2 for t in result.summary_history)
    for item in result.summary_history:
        assert item["text"] == " ".join(texts[i] for i in item["source_indices"])


def test_convergence_does_not_skip_scheduled_summaries():
    texts = ["Skills: python.", "Skills: python.", "Skills: sales.", "Skills: sales."]
    encoder = MemoizedEncoder(HashEncoder())
    x = encoder.encode(texts)
    result = fit(x, 2, iterations=12, summary_every=4, texts=texts, encoder=encoder)
    assert [t["step"] for t in result.trace if t["update"] == "summary"] == [4, 8]
    assert len(result.trace) == 12


def test_extraction_is_grounded_deduplicated_and_final(jobs):
    part = jobs.cohort(True).take(np.arange(40))
    encoder = MemoizedEncoder(HashEncoder())
    x = encoder.encode(part.texts)
    result = fit(x, 3, iterations=8, summary_every=3, texts=part.texts, encoder=encoder, q=3)
    descriptions = describe(part, x, result.labels, 3)
    for detail in descriptions:
        source = [part.rows.index[part.rows.row_index.eq(i)][0] for i in detail["source_row_indices"]]
        assert all(result.labels[i] == detail["cluster"] for i in source)
        assert detail["summary"] == " ".join(part.texts[i] for i in source)
        assert len({part.texts[i] for i in source}) == len(source)
        assert 0 <= detail["skill_coverage"] <= 1
    texts = ["same", "same", "different"]
    summary = extract_summary(texts, np.ones((3, 2)), np.arange(3), q=5)
    assert summary.source_indices == (0, 2)


def test_empty_clusters_and_invalid_parameters():
    result = fit(np.ones((5, 2)), 3, iterations=3)
    assert len(np.unique(result.labels)) == 3
    assert np.isfinite(result.centers).all()
    assert any(t["empty_repairs"] for t in result.trace)
    with pytest.raises(ValueError):
        fit(np.ones((2, 2)), 3)
    with pytest.raises(ValueError):
        fit(np.array([[np.nan], [1.]]), 1)
    with pytest.raises(ValueError):
        fit(sparse.eye(4, format="csr"), 2, summary_every=2)


def test_evaluation_ignores_unclassified_labels(jobs):
    part = jobs.take(np.arange(50))
    embedding = MemoizedEncoder(HashEncoder()).encode(part.texts)
    predicted = np.arange(50) % 3
    baseline = quality(part, embedding, predicted, np.arange(50))
    part.rows.loc[~part.rows.classification_status.eq("classified"), "job_category"] = "changed"
    changed = quality(part, embedding, predicted, np.arange(50))
    assert baseline == changed


def test_stability_aligns_intersection_not_array_positions():
    runs = [{"id": 0, "row_indices": np.array([7, 3, 9, 11]), "labels": np.array([0, 0, 1, 1])},
            {"id": 1, "row_indices": np.array([9, 7, 3, 12]), "labels": np.array([0, 1, 1, 0])}]
    pair = pairwise_stability(runs)[0]
    assert pair["overlap_n"] == 3 and pair["ari"] == 1 and pair["nmi"] == 1
    runs[1]["row_indices"] = np.array([21, 22, 23, 24])
    disjoint = pairwise_stability(runs)[0]
    assert disjoint["overlap_n"] == 0 and disjoint["ari"] is None


def test_encoder_validates_and_memoizes():
    class Bad:
        def encode(self, texts):
            return np.zeros((len(texts), 3))

    with pytest.raises(ValueError, match="nonzero"):
        MemoizedEncoder(Bad()).encode(["a"])
    encoder = MemoizedEncoder(HashEncoder())
    x = encoder.encode(["python sql", "python sql"])
    np.testing.assert_allclose(x[0], x[1])
    encoder.encode(["python sql"])
    assert encoder.encoded_texts == 1


def test_real_backend_options_without_install_or_network(monkeypatch):
    from types import SimpleNamespace
    calls = {}

    class FakeModel:
        device = "cuda"

        def __init__(self, model, **kwargs):
            calls.update(model=model, **kwargs)

        def __getitem__(self, i):
            return SimpleNamespace(auto_model=SimpleNamespace(config=SimpleNamespace(_commit_hash="resolved")))

        def encode(self, texts, **kwargs):
            calls["encode"] = kwargs
            return np.ones((len(texts), 3))

    monkeypatch.setitem(sys.modules, "sentence_transformers", SimpleNamespace(SentenceTransformer=FakeModel))
    backend = SentenceTransformerEncoder(device="cuda", revision="commit", local_files_only=True)
    backend.encode(["Skills: python."])
    assert calls["model"] == "Qwen/Qwen3-Embedding-0.6B"
    assert calls["local_files_only"] and not calls["trust_remote_code"]
    assert calls["revision"] == "commit"
    assert calls["encode"]["prompt"] == ""
    assert backend.metadata["resolved_revision"] == "resolved"


def test_cli_offline_end_to_end_and_no_input_writes(jobs, tmp_path, monkeypatch):
    # 真数据保留在原位置，只把结果根目录映射到 pytest 临时目录。
    before = {path: sha256(ROOT / path) for path in jobs.audit["inputs"]}
    import part04_bonus.knlpmeans.run as runner
    monkeypatch.setattr(runner, "load_jobs", lambda root: jobs)
    args = parser().parse_args(["--root", str(tmp_path), "--backend", "hash", "--limit", "60", "--k", "3",
                               "--seeds", "0", "1", "--iterations", "6", "--summary-every", "2"])
    config = run(args)
    output = tmp_path / "outputs/bonus/knlpmeans"
    assert config["encoder"]["smoke_only"]
    for path in output.glob("*.csv"):
        assert path.with_suffix(".md").exists()
    metrics = pd.read_csv(output / "metrics.csv")
    assert len(metrics) == 12
    assert metrics.groupby(["cohort", "seed"]).n.nunique().eq(1).all()
    summaries = pd.read_csv(output / "summaries.csv")
    assert len(summaries) == 36 and summaries.summary.str.len().min() > 0
    assert "Skills:" in (output / "cluster_summaries.md").read_text(encoding="utf-8")
    history = json.loads((output / "summary_history.json").read_text())
    assert {row["step"] for row in history} == {2, 4}
    after = {path: sha256(ROOT / path) for path in jobs.audit["inputs"]}
    assert before == after
    with pytest.raises(ValueError, match="not empty"):
        run(args)
    args.output = tmp_path / "data/processed"
    with pytest.raises(ValueError, match="output must"):
        run(args)


def test_paired_deltas_use_seed_alignment():
    from part04_bonus.knlpmeans.reporting import METRICS
    records = []
    for method, seeds, offset in [("knlpmeans", [0, 1, 2], 0.2), ("embedding_kmeans", [2, 0, 1], 0), ("tfidf_kmeans", [1, 2, 0], -0.1)]:
        for seed in seeds:
            records.append({"cohort": "full", "method": method, "seed": seed, **{m: seed / 10 + offset for m in METRICS}})
    _, paired = aggregate(records)
    for row in paired:
        expected = 0.2 if row["baseline"] == "embedding_kmeans" else 0.3
        assert row["mean_delta"] == pytest.approx(expected)
        assert row["bootstrap_low"] == pytest.approx(expected)
        assert row["bootstrap_high"] == pytest.approx(expected)
