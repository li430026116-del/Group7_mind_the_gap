"""输入形式实验的离线配对、句子溯源及复现回归。"""

from dataclasses import replace
import json
from pathlib import Path
import re
import socket
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from part04_bonus.knlpmeans.algorithm import fit
from part04_bonus.knlpmeans.data import sha256
from part04_bonus.knlpmeans.embedding import HashEncoder, MemoizedEncoder
from part04_bonus.knlpmeans.evaluation import describe, pairwise_stability
from part04_bonus.knlpmeans.paired import validate_protocol
from part04_bonus.knlpmeans.paired_reporting import paired_contrasts
from part04_bonus.knlpmeans.reporting import METRICS
from part04_bonus.knlpmeans.run import ROOT, parser, run
from part04_bonus.knlpmeans.text_inputs import load_paired_jobs, SentencePool, TextPolicy, skill_matcher


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """测试不得依赖模型缓存或下载。"""
    def fail(*args, **kwargs):
        raise AssertionError("No network in offline tests")
    monkeypatch.setattr(socket.socket, "connect", fail)
    monkeypatch.setattr(socket, "create_connection", fail)


@pytest.fixture(scope="module")
def paired_jobs():
    """共享真实只读接口，计算时只取小子集。"""
    return load_paired_jobs(ROOT)


class WordTokenizer:
    """不安装 transformers 的长度/偏移替身。"""
    is_fast = True

    def num_special_tokens_to_add(self, pair=False):
        return 2

    def __call__(self, text, **kwargs):
        spans = [m.span() for m in re.finditer(r"\S+", text)]
        return {"input_ids": list(range(len(spans))), "offset_mapping": spans}

    def encode(self, text, add_special_tokens=True):
        return self(text)["input_ids"] + ([101, 102] if add_special_tokens else [])


def test_real_pairing_and_common_dedup(paired_jobs):
    skills, descriptions = paired_jobs
    assert skills.rows.equals(descriptions.rows)
    assert len(skills.rows) == 12069
    assert len(skills.cohort(True).rows) == 9548
    assert descriptions.audit["missing_description_excluded"] == 0
    assert skills.cohort(True).rows.row_index.equals(descriptions.cohort(True).rows.row_index)
    assert "job_title" not in descriptions.rows
    assert descriptions.texts[0].startswith("Company Description\n")


def test_missing_description_excluded_from_both_inputs(monkeypatch, paired_jobs):
    import part04_bonus.knlpmeans.text_inputs as module
    skills, _ = paired_jobs
    monkeypatch.setattr(module, "load_jobs", lambda root: skills)
    real_read = module.pd.read_csv

    def missing(*args, **kwargs):
        result = real_read(*args, **kwargs)
        result.loc[result.job_link.eq(skills.rows.iloc[0].job_link), "job_summary"] = "   "
        return result

    monkeypatch.setattr(module.pd, "read_csv", missing)
    left, right = module.load_paired_jobs(ROOT)
    assert len(left.rows) == len(skills.rows) - 1
    assert left.rows.equals(right.rows)
    assert left.audit["missing_description_excluded"] == 1


def test_visible_prefix_and_no_cut_sentence_or_tail():
    policy = TextPolicy(SimpleNamespace(model=SimpleNamespace(tokenizer=WordTokenizer())), 9)
    source = "Build data systems. Support reliable pipelines. This last sentence extends beyond the limit."
    visible, audit = policy.prepare(source)
    assert audit["truncated"] and audit["effective_tokens"] == 9
    assert visible.endswith("This")
    backend = HashEncoder()
    pool = SentencePool([visible], backend.encode, original_texts=[source])
    assert [r["text"] for r in pool.records] == ["Build data systems.", "Support reliable pipelines."]
    extract = pool.extractor([0], backend.encode([visible]), policy)
    summary = extract(np.array([0]), 5)
    assert len(summary.source_indices) == 1
    assert policy.fits(summary.text)
    start, end = summary.source_spans[0]
    assert summary.text == source[start:end]
    assert not policy.fits("one two three four five six seven eight")


def test_sentence_sources_subset_and_actual_centroid_update():
    texts = ("Build python systems. Maintain pipelines.", "Build python systems. Analyze data.",
             "Prepare clinical reports. Support patients.", "Analyze data. Maintain dashboards.")
    encoder = MemoizedEncoder(HashEncoder())
    x = encoder.encode(texts)
    policy = TextPolicy(encoder.backend, 4096)
    pool = SentencePool(texts, encoder.backend.encode)
    subset = np.array([1, 3])
    extractor = pool.extractor(subset, x[subset], policy)
    summary = extractor(np.array([0, 1]), 5)
    assert len(set(summary.source_indices)) == len(summary.source_indices)
    pieces = [texts[subset[i]][a:b] for i, (a, b) in zip(summary.source_indices, summary.source_spans)]
    assert summary.text == " ".join(pieces)
    assert len(set(pieces)) == len(pieces)
    calls = []

    def spy(indices, q):
        calls.append(indices.copy())
        return pool.extractor(np.arange(4), x, policy)(indices, q)

    fitted = fit(x, 2, seed=0, iterations=3, summary_every=2, texts=texts, encoder=encoder,
                 q=2, summarizer=spy)
    assert len(calls) == 2
    assert all(r["source_spans"] for r in fitted.summary_history)
    assert {r["text"] for r in fitted.summary_history}.issubset(encoder.cache)


def test_description_coverage_uses_extracted_words(paired_jobs):
    jobs = paired_jobs[1].take(np.arange(10))
    x = MemoizedEncoder(HashEncoder()).encode(jobs.texts)
    from part04_bonus.knlpmeans.algorithm import Summary
    details = describe(jobs, x, np.arange(10) % 2, 1,
                       summarizer=lambda indices, q: Summary("zzzzqwerty", (int(indices[0]),)),
                       skill_selector=skill_matcher(jobs.vocabulary))
    assert all(r["selected_skill_count"] == r["skill_coverage"] == r["skill_prevalence_difference"] == 0 for r in details)


def test_production_protocol_frozen_and_revision_pinned():
    args = parser().parse_args(["--experiment", "input-form"])
    protocol, smoke = validate_protocol(args)
    assert not smoke and args.revision == protocol["revision"] and len(args.revision) == 40
    args.k = 9
    with pytest.raises(ValueError, match="Frozen protocol mismatch"):
        validate_protocol(args)
    args.k, args.revision = 8, "main"
    with pytest.raises(ValueError, match="revision"):
        validate_protocol(args)


def test_interaction_pairs_seeds_not_positions():
    results = {}
    for form, offset in [("skills", .1), ("descriptions", .3)]:
        rows = []
        for method, order in [("knlpmeans", [0, 1]), ("embedding_kmeans", [1, 0]), ("tfidf_kmeans", [0, 1])]:
            for seed in order:
                rows.append({"cohort": "deduplicated", "method": method, "seed": seed,
                             **{m: seed + (offset if method == "knlpmeans" else 0)
                                for m in (*METRICS, "silhouette_skill_anchor_cosine")}})
        results[form] = {"metrics": rows}
    raw, aggregate = paired_contrasts(results)
    for row in aggregate:
        if row["contrast"] == "descriptions_minus_skills":
            assert row["mean_delta"] == pytest.approx(.2)
            assert row["bootstrap_low"] == pytest.approx(.2)
            assert row["bootstrap_high"] == pytest.approx(.2)
    results["skills"]["metrics"].pop()
    with pytest.raises(ValueError, match="paired seed"):
        paired_contrasts(results)


def test_paired_cli_reconstructable_offline(paired_jobs, tmp_path, monkeypatch):
    import part04_bonus.knlpmeans.paired as runner
    monkeypatch.setattr(runner, "load_paired_jobs", lambda root: paired_jobs)
    before = {p: sha256(ROOT / p) for p in paired_jobs[0].audit["inputs"]}
    args = parser().parse_args(["--root", str(tmp_path), "--experiment", "input-form", "--backend", "hash",
                               "--limit", "40", "--k", "3", "--seeds", "0", "1", "--iterations", "6", "--summary-every", "2"])
    metadata = run(args)
    output = tmp_path / "outputs/bonus/knlpmeans"
    assert metadata["status"] == "complete" and metadata["smoke_only"]
    for path in output.rglob("*.csv"):
        assert path.with_suffix(".md").exists()
    frames = [pd.read_csv(output / form / "assignments.csv") for form in ("skills", "descriptions")]
    columns = ["cohort", "method", "seed", "row_index"]
    pd.testing.assert_frame_equal(frames[0][columns], frames[1][columns])
    for form in ("skills", "descriptions"):
        assignments = pd.read_csv(output / form / "subsample_assignments.csv")
        observed = pd.read_csv(output / form / "stability.csv")
        for (cohort, method), group in assignments.groupby(["cohort", "method"]):
            runs = [{"id": seed, "row_indices": sub.row_index.to_numpy(), "labels": sub.cluster.to_numpy()}
                    for seed, sub in group.groupby("seed")]
            actual = pairwise_stability(runs)[0]
            expected = observed[observed.cohort.eq(cohort) & observed.method.eq(method) & observed.type.eq("group_subsample")].iloc[0]
            assert actual["ari"] == pytest.approx(expected.ari)
            assert actual["overlap_n"] == expected.overlap_n
        # 直接从落盘文档向量、岗位映射和评价样本复算共同嵌入空间指标。
        from sklearn.metrics import silhouette_score
        vectors = np.load(output / form / "artifacts/document_embeddings.npy")
        doc_rows = [r["row_index"] for r in map(json.loads, (output / form / "artifacts/documents.jsonl").read_text(encoding="utf-8").splitlines())]
        positions = {row: i for i, row in enumerate(doc_rows)}
        samples = pd.read_csv(output / "sampling.csv")
        selected = samples[samples.cohort.eq("deduplicated") & samples.type.eq("silhouette")].sort_values("position").row_index.tolist()
        main = pd.read_csv(output / form / "assignments.csv")
        labels = main[main.cohort.eq("deduplicated") & main.method.eq("knlpmeans") & main.seed.eq(0)].set_index("row_index").loc[selected, "cluster"]
        score = silhouette_score(vectors[[positions[i] for i in selected]], labels, metric="cosine")
        metrics = pd.read_csv(output / form / "metrics.csv")
        expected = metrics[metrics.cohort.eq("deduplicated") & metrics.method.eq("knlpmeans") & metrics.seed.eq(0)].iloc[0]
        assert score == pytest.approx(expected.silhouette_embedding_cosine)
    docs = {r["row_index"]: r["text"] for r in map(json.loads, (output / "descriptions/artifacts/documents.jsonl").read_text(encoding="utf-8").splitlines())}
    summaries = pd.read_csv(output / "descriptions/summaries.csv")
    for row in summaries.itertuples():
        ids, spans = json.loads(row.source_row_indices), json.loads(row.source_spans)
        assert row.summary == " ".join(docs[i][a:b] for i, (a, b) in zip(ids, spans))
    history = json.loads((output / "descriptions/summary_history.json").read_text(encoding="utf-8"))
    for row in history:
        assert row["text"] == " ".join(docs[i][a:b] for i, (a, b) in zip(row["source_row_indices"], row["source_spans"]))
    assert {r["run_kind"] for r in history} == {"main", "group_subsample"}
    manifest = json.loads((output / "artifact_manifest.json").read_text(encoding="utf-8"))
    assert all(sha256(output / r["path"]) == r["sha256"] for r in manifest)
    assert before == {p: sha256(ROOT / p) for p in before}
    assert pd.read_csv(output / "blind_review.csv").readability_1_to_5.isna().all()
    with pytest.raises(ValueError, match="not empty"):
        run(args)
