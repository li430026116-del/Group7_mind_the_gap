"""固定协议的输入形式配对实验；真实模型由组员在本机 GPU 运行。"""

from dataclasses import replace
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
import json
from pathlib import Path
import platform
import subprocess
import time

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score

from .algorithm import fit
from .data import group_subsample, sha256
from .embedding import HashEncoder, MemoizedEncoder, SentenceTransformerEncoder
from .evaluation import METHODS, describe, pairwise_stability, quality
from .reporting import write_overview
from .text_inputs import load_paired_jobs, SentencePool, skill_matcher, TextPolicy


PROTOCOL = Path(__file__).with_name("input_form_protocol.json")
FIXED = ("model", "k", "seeds", "iterations", "summary_every", "summary_sentences",
         "sample_fraction", "silhouette_sample", "max_length", "prompt")


def write_json(path, value):
    """保存可直接检查的 Unicode 元数据。"""
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def write_jsonl(path, records):
    """流式保存逐文本审计，避免额外的大字符串副本。"""
    with path.open("w", encoding="utf-8") as stream:
        for row in records:
            stream.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_table(output, name, records, explanation):
    """每份 CSV 配套交代分母和口径。"""
    pd.DataFrame(records).to_csv(output / f"{name}.csv", index=False, encoding="utf-8-sig")
    (output / f"{name}.md").write_text(f"# {name}\n\n{explanation}\n", encoding="utf-8")


def validate_protocol(args):
    """正式实验拒绝事后参数覆盖；哈希/子集运行显式标记为 smoke。"""
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    smoke = args.backend == "hash" or args.limit is not None
    if not smoke:
        for key in FIXED:
            if getattr(args, key) != protocol[key]:
                raise ValueError(f"Frozen protocol mismatch: {key}; do not tune after seeing results")
    if args.revision not in (None, protocol["revision"]):
        raise ValueError("revision must match input_form_protocol.json")
    args.revision = protocol["revision"]
    if len(set(args.seeds)) != len(args.seeds) or len(args.seeds) < 2:
        raise ValueError("At least two distinct seeds are required")
    if not (args.k >= 2 and 0 < args.summary_every < args.iterations and args.summary_sentences > 0):
        raise ValueError("Invalid clustering budget")
    if not (0 < args.sample_fraction < 1 and args.silhouette_sample > args.k):
        raise ValueError("Invalid evaluation sampling")
    if args.limit is not None and args.limit <= args.k:
        raise ValueError("limit must exceed k")
    if args.batch_size < 1 or args.max_length < 2:
        raise ValueError("Invalid encoder budget")
    return protocol, smoke


def run_paired(args):
    """一条命令完成两输入、两口径、三方法；先落盘协议再编码。"""
    from .paired_reporting import write_paired_reports

    protocol, smoke = validate_protocol(args)
    root = args.root.resolve()
    output = (root / args.output).resolve()
    if not output.is_relative_to((root / "outputs/bonus/knlpmeans").resolve()):
        raise ValueError("output must be under outputs/bonus/knlpmeans")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory is not empty; choose a new run directory")
    skills, descriptions = load_paired_jobs(root)
    if args.limit:
        indices = np.arange(min(args.limit, len(skills.rows)))
        skills, descriptions = skills.take(indices), descriptions.take(indices)
    if len(skills.cohort(True).rows) <= args.k:
        raise ValueError("Each cohort needs more than k rows")
    if not skills.rows.row_index.equals(descriptions.rows.row_index):
        raise ValueError("Paired row mismatch")
    output.mkdir(parents=True)
    (output / ".gitignore").write_text("# 本地复核中间件，不提交嵌入缓存\n**/artifacts/\n", encoding="utf-8")
    write_json(output / "protocol.json", protocol)
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    dirty = subprocess.run(["git", "diff", "--name-only"], cwd=root, capture_output=True, text=True)
    versions = {"python": platform.python_version()}
    for package in ("numpy", "pandas", "scipy", "scikit-learn", "torch", "transformers", "sentence-transformers"):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            versions[package] = "not-installed"
    config = {"status": "running", "started_at_utc": datetime.now(timezone.utc).isoformat(),
              "smoke_only": smoke, "protocol": protocol,
              "protocol_sha256": sha256(PROTOCOL), "git_commit": git.stdout.strip(),
              "tracked_dirty_files": dirty.stdout.splitlines(), "versions": versions,
              "arguments": {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
              "audit": skills.audit, "cohorts": {}, "forms": {}}
    # 代码哈希包含未提交实现，便于验证 smoke 运行和后续正式执行的来源。
    config["code_sha256"] = {p.name: sha256(p) for p in sorted(Path(__file__).parent.glob("*.py"))}
    write_json(output / "run_metadata.json", config)
    started = time.perf_counter()
    try:
        cohorts, sampling, memberships = {}, [], []
        for cohort, dedup in (("deduplicated", True), ("full", False)):
            mask = ~skills.rows.summary_group_id.duplicated().to_numpy() if dedup else np.ones(len(skills.rows), bool)
            positions = np.flatnonzero(mask)
            rows = skills.rows.iloc[positions].reset_index(drop=True)
            sample = np.random.default_rng(42).choice(len(rows), min(args.silhouette_sample, len(rows)), replace=False)
            subsamples = {seed: group_subsample(rows, args.sample_fraction, seed) for seed in args.seeds}
            if any(len(subset) <= args.k for subset in subsamples.values()):
                raise ValueError("Subsample too small for k")
            cohorts[cohort] = (positions, sample, subsamples)
            config["cohorts"][cohort] = len(rows)
            memberships.extend({"cohort": cohort, **row} for row in rows[
                ["row_index", "job_link", "summary_group_id", "linkedin_job_id", "duplicate_group"]].to_dict("records"))
            for kind, seed, selected in [("silhouette", 42, sample)] + [("group_subsample", s, v) for s, v in subsamples.items()]:
                sampling.extend({"cohort": cohort, "type": kind, "seed": seed, "position": rank,
                                 "row_index": int(rows.iloc[i].row_index)} for rank, i in enumerate(selected))
        write_table(output, "cohorts", memberships, "每行一个口径的有效岗位。两输入共用；描述缺失先共同剔除，再按原矩阵顺序去重；full 保留重复。")
        write_table(output, "sampling", sampling, "两输入三方法共用的轮廓样本及组抽样。position 保存顺序；抽样单位为描述组与编号的传递闭包。组抽样初始化固定 42。")
        backend = HashEncoder() if args.backend == "hash" else SentenceTransformerEncoder(
            model=args.model, revision=args.revision, device=args.device, batch_size=args.batch_size,
            max_length=args.max_length, prompt=args.prompt, local_files_only=args.local_files_only)
        if args.backend == "hash":
            backend.vectorizer.set_params(token_pattern=r"(?u)\b\w+\b")
        else:
            resolved = backend.metadata.get("resolved_revision")
            if resolved and resolved != args.revision:
                raise ValueError("Loaded model revision differs from pinned revision")
            # from_pretrained(revision=完整 SHA) 是加载契约；新版 transformers 未必暴露 _commit_hash。
            backend.metadata["pinned_revision"] = args.revision
            backend.metadata["revision_evidence"] = "Hugging Face loader requested immutable commit SHA"
            import torch
            torch.manual_seed(42)
            if torch.cuda.is_available():
                torch.cuda.manual_seed_all(42)
                torch.backends.cuda.matmul.allow_tf32 = False
                config["gpu"] = torch.cuda.get_device_name()
                config["cuda"] = torch.version.cuda
        config["encoder"] = backend.metadata
        results = {}
        for form, jobs in (("skills", skills), ("descriptions", descriptions)):
            print(f"Preparing {form}: {len(jobs.rows)} paired documents", flush=True)
            form_output = output / form
            artifacts = form_output / "artifacts"
            artifacts.mkdir(parents=True)
            encoder, policy = MemoizedEncoder(backend), TextPolicy(backend, args.max_length)
            effective, audits, documents = [], [], []
            for row_index, text in zip(jobs.rows.row_index, jobs.texts):
                visible, audit = policy.prepare(text)
                effective.append(visible)
                audits.append({"row_index": int(row_index), **audit})
                documents.append({"row_index": int(row_index), "text": text, "effective_text": visible})
            write_table(form_output, "length_audit", audits, "分母为配对全量岗位，每行记录原文与实际输入长度/哈希。tokens 含 special tokens；hash 后端 token 字段缺失，不代表模型没有截断。主分析截断率需用 cohorts.csv 去重行集合筛选。")
            write_jsonl(artifacts / "documents.jsonl", documents)
            t0 = time.perf_counter()
            embeddings = encoder.encode(effective)
            np.save(artifacts / "document_embeddings.npy", embeddings)
            document_seconds = time.perf_counter() - t0
            jobs = replace(jobs, texts=tuple(effective))
            pool = None
            if form == "descriptions":
                options = {**protocol["description_tfidf"], "ngram_range": tuple(protocol["description_tfidf"]["ngram_range"])}
                vectorizer = TfidfVectorizer(**options)
                jobs = replace(jobs, tfidf=vectorizer.fit_transform(effective).tocsr())
                write_json(artifacts / "tfidf_vocabulary.json", {"vocabulary": {w: int(i) for w, i in vectorizer.vocabulary_.items()}, "idf": vectorizer.idf_.tolist(), "fit_population": "paired full effective descriptions"})
                t0 = time.perf_counter()
                pool = SentencePool(effective, backend.encode, artifacts / "sentence_embeddings.npy",
                                    original_texts=tuple(d["text"] for d in documents))
                write_jsonl(artifacts / "sentences.jsonl", ({**r, "row_index": int(jobs.rows.iloc[r["row"]].row_index)} for r in pool.records))
                sentence_seconds = time.perf_counter() - t0
            else:
                sentence_seconds = 0.0
            sparse.save_npz(artifacts / "tfidf.npz", jobs.tfidf)
            results[form] = run_form(args, jobs, embeddings, encoder, policy, pool, cohorts, skills,
                                     form_output, config, form)
            # 摘要/文档向量统一留存。句子向量另存，避免在内存重复缓存全部句子。
            keys = list(encoder.cache)
            write_jsonl(artifacts / "encoded_texts.jsonl", ({"vector_index": i, "text": t, **policy.prepare(t)[1]} for i, t in enumerate(keys)))
            vectors = np.lib.format.open_memmap(artifacts / "encoded_vectors.npy", mode="w+", dtype="float64",
                                               shape=(len(keys), encoder.dimension))
            for i, text in enumerate(keys):
                vectors[i] = encoder.cache[text]
            vectors.flush()
            del vectors
            config["forms"][form] = {"document_embedding_seconds": document_seconds,
                                     "sentence_embedding_seconds": sentence_seconds,
                                     "sentence_occurrences": len(pool.records) if pool else 0,
                                     "unique_texts_encoded_excluding_sentences": encoder.encoded_texts,
                                     "tfidf_zero_rows": int((jobs.tfidf.getnnz(axis=1) == 0).sum()),
                                     "truncated_documents": sum(r["truncated"] for r in audits),
                                     "token_counts_available": policy.tokenizer is not None}
            write_json(output / "run_metadata.json", config)
            del encoder, pool, embeddings, policy
        write_paired_reports(output, results, config)
        config.update(status="complete", elapsed_seconds=time.perf_counter() - started)
        write_json(output / "run_metadata.json", config)
        write_json(output / "artifact_manifest.json", [
            {"path": p.relative_to(output).as_posix(), "sha256": sha256(p), "bytes": p.stat().st_size}
            for p in sorted(output.rglob("*")) if p.is_file() and p.name != "artifact_manifest.json"])
    except Exception as exc:
        config.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        write_json(output / "run_metadata.json", config)
        raise
    print(f"Paired experiment complete: {output}", flush=True)
    return config


def run_form(args, jobs, embeddings, encoder, policy, pool, cohorts, skills, output, config, form):
    """同一输入的全部运行；抽句器同时供迭代和三方法事后解释使用。"""
    metrics, summaries, assignments, subsample_assignments, traces, history, stability = [], [], [], [], [], [], []
    match_skills = skill_matcher(jobs.vocabulary) if pool else None
    for cohort, (positions, sample, subsamples) in cohorts.items():
        data, x_embed = jobs.take(positions), embeddings[positions]
        summarizer = pool.extractor(positions, x_embed, policy) if pool else None
        for method in METHODS:
            print(f"{form} / {cohort} / {method}", flush=True)
            seed_runs, sub_runs = [], []
            for seed in args.seeds:
                x = data.tfidf if method == "tfidf_kmeans" else x_embed
                options = {"summary_every": args.summary_every, "texts": data.texts, "encoder": encoder,
                           "q": args.summary_sentences, "summarizer": summarizer} if method == "knlpmeans" else {}
                started = time.perf_counter()
                before = encoder.encoded_texts
                fitted = fit(x, args.k, seed, args.iterations, **options)
                fit_seconds = time.perf_counter() - started
                new_summary_embeddings = encoder.encoded_texts - before
                details = describe(data, x_embed, fitted.labels, args.summary_sentences, summarizer, match_skills)
                # 最终解释也留存向量，和参与迭代的历史摘要分开记录。
                encoder.encode([detail["summary"] for detail in details])
                quality_row = quality(data, x_embed, fitted.labels, sample)
                sampled = fitted.labels[sample]
                valid = 1 < len(np.unique(sampled)) < len(sample)
                quality_row["silhouette_skill_anchor_cosine"] = float(silhouette_score(
                    skills.tfidf[positions][sample], sampled, metric="cosine")) if valid else None
                metrics.append({"cohort": cohort, "method": method, "seed": seed, **quality_row,
                                "mean_skill_coverage": float(np.mean([d["skill_coverage"] for d in details])),
                                "mean_skill_prevalence_difference": float(np.mean([d["skill_prevalence_difference"] for d in details])),
                                "fit_seconds": fit_seconds, "new_summary_embeddings": new_summary_embeddings,
                                "fit_explain_evaluate_seconds": time.perf_counter() - started})
                for detail in details:
                    summaries.append({"cohort": cohort, "method": method, "seed": seed,
                                      **detail, "source_row_indices": json.dumps(detail["source_row_indices"]),
                                      "source_spans": json.dumps(detail["source_spans"]),
                                      "summary_words": len(detail["summary"].split())})
                ids = data.rows.row_index.to_numpy()
                seed_runs.append({"id": seed, "row_indices": ids, "labels": fitted.labels})
                save_fit(fitted, ids, cohort, method, seed, "main", assignments, traces, history)
                subset = subsamples[seed]
                part, subembedding = data.take(subset), x_embed[subset]
                subsummary = pool.extractor(positions[subset], subembedding, policy) if pool else None
                suboptions = {**options, "texts": part.texts, "summarizer": subsummary} if options else {}
                subx = part.tfidf if method == "tfidf_kmeans" else subembedding
                subfit = fit(subx, args.k, 42, args.iterations, **suboptions)
                subids = part.rows.row_index.to_numpy()
                sub_runs.append({"id": seed, "row_indices": subids, "labels": subfit.labels})
                save_fit(subfit, subids, cohort, method, seed, "group_subsample", subsample_assignments, traces, history)
            for kind, runs in (("seed", seed_runs), ("group_subsample", sub_runs)):
                stability.extend({"cohort": cohort, "method": method, "type": kind, **pair} for pair in pairwise_stability(runs))
    form_config = {**config, "status": "complete", "input_form": form,
                   "encoder": {**config["encoder"], "smoke_only": config["smoke_only"]}}
    write_json(output / "run_metadata.json", form_config)
    write_json(output / "summary_history.json", history)
    common = (f"输入：{form}；岗位数：{config['cohorts']}。与另一输入严格配对，见上级 cohorts.csv / sampling.csv。"
              "主分析按 summary_group_id 保留第一条，full 保留重复。hash/limit 仅验证流程。"
              "描述可能复述职位名，heuristic ARI/NMI 仅作污染敏感的辅助指标，不用于选择参数。")
    descriptions = {
        "metrics": "每行口径×方法×种子；sample_n 是共同轮廓样本分母，classified_n 是启发式标签分母。三方法在同一输入的两个参考空间评估；skill_anchor 为跨输入同一技能 TF-IDF 空间。摘要代理按簇等权；描述只匹配摘要中实际出现的规范技能，不能直接与技能档案的覆盖率等同。",
        "summaries": "每行最终簇；size 为簇人数。source_row_indices 与 source_spans 一一对应；描述 span 是换行统一后原文的 [start,end) 字符偏移。技能档案 span 为空。描述每岗位最多一句，重复句去重，预算可能少于五句。",
        "assignments": "每行主运行中的一个岗位；跨方法簇编号需先匹配。",
        "subsample_assignments": "每行重复组子抽样中的一个岗位；seed 是组抽样种子，算法初始化固定 42。可独立重算交集稳定性。",
        "stability": "每行一对运行，分母 overlap_n；seed 与 group_subsample 两类。配对相关，不能把十对当十个独立样本。",
        "iteration_trace": "每行一个更新；run_kind 区分主运行和组子样本；assignment_sse 非单调，最后一轮均值更新。"}
    tables = {"metrics": metrics, "summaries": summaries, "assignments": assignments,
              "subsample_assignments": subsample_assignments, "stability": stability, "iteration_trace": traces}
    for name, rows in tables.items():
        write_table(output, name, rows, descriptions[name] + "\n\n" + common)
    write_overview(output, metrics, stability, summaries, form_config)
    return {"metrics": metrics, "summaries": summaries, "assignments": assignments, "stability": stability}


def save_fit(fitted, ids, cohort, method, seed, kind, assignments, traces, history):
    """把局部算法索引转回不可变的原矩阵行号，保留子抽样历史。"""
    identity = {"cohort": cohort, "method": method, "seed": seed, "run_kind": kind}
    assignments.extend({**identity, "row_index": int(row), "cluster": int(cluster)} for row, cluster in zip(ids, fitted.labels))
    traces.extend({**identity, **step} for step in fitted.trace)
    for item in fitted.summary_history:
        history.append({**identity, **{k: v for k, v in item.items() if k != "source_indices"},
                        "source_row_indices": [int(ids[i]) for i in item["source_indices"]]})
