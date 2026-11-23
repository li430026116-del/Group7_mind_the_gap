"""命令行：真实嵌入实验及离线、可复现的流程验证。"""

import argparse
import json
import platform
import time
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np
import pandas as pd
import scipy
import sklearn

from .algorithm import fit
from .data import group_subsample, load_jobs
from .embedding import DEFAULT_MODEL, HashEncoder, MemoizedEncoder, SentenceTransformerEncoder
from .evaluation import METHODS, describe, pairwise_stability, quality
from .reporting import write_overview


ROOT = Path(__file__).resolve().parents[2]


def parser():
    """路径以仓库根目录为基准；种子、抽样和模型参数均可配置。"""
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--experiment", choices=["skills", "input-form"], default="skills")
    p.add_argument("--root", type=Path, default=ROOT)
    p.add_argument("--output", type=Path, default=Path("outputs/bonus/knlpmeans"))
    p.add_argument("--backend", choices=["sentence-transformers", "hash"], default="sentence-transformers")
    p.add_argument("--model", default=DEFAULT_MODEL)
    p.add_argument("--revision", default=None)
    p.add_argument("--device", default=None)
    p.add_argument("--batch-size", type=int, default=16)
    p.add_argument("--max-length", type=int, default=4096)
    p.add_argument("--prompt", default="")
    p.add_argument("--local-files-only", action="store_true")
    p.add_argument("--k", type=int, default=8)
    p.add_argument("--seeds", nargs="+", type=int, default=[0, 1, 2, 3, 4])
    p.add_argument("--iterations", type=int, default=120)
    p.add_argument("--summary-every", type=int, default=20)
    p.add_argument("--summary-sentences", type=int, default=5)
    p.add_argument("--sample-fraction", type=float, default=0.8)
    p.add_argument("--silhouette-sample", type=int, default=1000)
    p.add_argument("--limit", type=int, default=None, help="只用于小样本流程验证，不代表真实全量结果")
    return p


def run(args):
    """运行两个口径、相同种子的三方法比较及重复组稳定性实验。"""
    if args.experiment == "input-form":
        from .paired import run_paired
        return run_paired(args)
    if len(set(args.seeds)) != len(args.seeds) or len(args.seeds) < 2:
        raise ValueError("At least two distinct seeds are required")
    if args.k < 2 or args.iterations < 2 or not 0 < args.summary_every < args.iterations:
        raise ValueError("Require k >= 2 and 0 < summary-every < iterations")
    if args.silhouette_sample < args.k + 1 or args.summary_sentences < 1:
        raise ValueError("Invalid silhouette sample size or summary length")
    if args.limit is not None and args.limit <= args.k:
        raise ValueError("limit must exceed k")
    if args.batch_size < 1 or args.max_length < 1:
        raise ValueError("batch-size and max-length must be positive")
    if not 0 < args.sample_fraction < 1:
        raise ValueError("sample-fraction must be in (0, 1) for stability evaluation")
    started = time.perf_counter()
    root = args.root.resolve()
    output = args.output if args.output.is_absolute() else root / args.output
    # 禁止任何结果目录覆盖只读 Part 02 输入。
    output = output.resolve()
    if not output.is_relative_to((root / "outputs" / "bonus" / "knlpmeans").resolve()):
        raise ValueError("output must be under outputs/bonus/knlpmeans")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory is not empty; choose a new run directory")
    jobs = load_jobs(root)
    backend = HashEncoder() if args.backend == "hash" else SentenceTransformerEncoder(
        model=args.model, device=args.device, batch_size=args.batch_size, revision=args.revision,
        local_files_only=args.local_files_only, max_length=args.max_length, prompt=args.prompt)
    encoder = MemoizedEncoder(backend)
    embedding_seconds = 0.0
    metrics, assignments, summaries, traces, history, stability = [], [], [], [], [], []
    cohorts = {}
    for cohort_name, dedup in (("deduplicated", True), ("full", False)):
        data = jobs.cohort(dedup)
        if args.limit:
            data = data.take(np.arange(min(args.limit, len(data.rows))))
        if len(data.rows) <= args.k:
            raise ValueError("Each cohort needs more than k eligible rows")
        cohorts[cohort_name] = len(data.rows)
        encoding_start = time.perf_counter()
        embeddings = encoder.encode(data.texts)
        embedding_seconds += time.perf_counter() - encoding_start
        sample = np.random.default_rng(42).choice(len(data.rows), size=min(args.silhouette_sample, len(data.rows)), replace=False)
        for method in METHODS:
            print(f"{cohort_name}: {method}", flush=True)
            seed_runs, subsample_runs = [], []
            for seed in args.seeds:
                x = data.tfidf if method == "tfidf_kmeans" else embeddings
                options = {"summary_every": args.summary_every, "texts": data.texts, "encoder": encoder,
                           "q": args.summary_sentences} if method == "knlpmeans" else {}
                t0 = time.perf_counter()
                encoded_before = encoder.encoded_texts
                fitted = fit(x, args.k, seed=seed, iterations=args.iterations, **options)
                fit_seconds = time.perf_counter() - t0
                new_summary_embeddings = encoder.encoded_texts - encoded_before
                details = describe(data, embeddings, fitted.labels, args.summary_sentences)
                row = {"cohort": cohort_name, "method": method, "seed": seed,
                       **quality(data, embeddings, fitted.labels, sample),
                       "mean_skill_coverage": float(np.mean([v["skill_coverage"] for v in details])),
                       "mean_skill_prevalence_difference": float(np.mean([v["skill_prevalence_difference"] for v in details])),
                       "fit_seconds": fit_seconds,
                       "new_summary_embeddings": new_summary_embeddings,
                       "fit_explain_evaluate_seconds": time.perf_counter() - t0}
                metrics.append(row)
                ids = data.rows.row_index.to_numpy()
                seed_runs.append({"id": seed, "row_indices": ids, "labels": fitted.labels})
                for i, cluster in enumerate(fitted.labels):
                    assignments.append({"cohort": cohort_name, "method": method, "seed": seed,
                                        "row_index": int(ids[i]), "cluster": int(cluster)})
                for detail in details:
                    detail["source_row_indices"] = json.dumps(detail["source_row_indices"])
                    summaries.append({"cohort": cohort_name, "method": method, "seed": seed, **detail})
                traces.extend({"cohort": cohort_name, "method": method, "seed": seed, **t} for t in fitted.trace)
                for item in fitted.summary_history:
                    history.append({"cohort": cohort_name, "method": method, "seed": seed,
                                    **{key: value for key, value in item.items() if key != "source_indices"},
                                    "source_row_indices": [int(ids[i]) for i in item["source_indices"]]})
                # 按完整重复连通组重新抽样；固定同一个初始化种子隔离样本扰动。
                subset = group_subsample(data.rows, args.sample_fraction, seed)
                if len(subset) <= args.k:
                    raise ValueError("Subsample too small for k")
                part = data.take(subset)
                subx = part.tfidf if method == "tfidf_kmeans" else embeddings[subset]
                suboptions = {"summary_every": args.summary_every, "texts": part.texts, "encoder": encoder,
                              "q": args.summary_sentences} if method == "knlpmeans" else {}
                subfit = fit(subx, args.k, seed=42, iterations=args.iterations, **suboptions)
                subsample_runs.append({"id": seed, "row_indices": part.rows.row_index.to_numpy(), "labels": subfit.labels})
            for kind, runs in (("seed", seed_runs), ("group_subsample", subsample_runs)):
                stability.extend({"cohort": cohort_name, "method": method, "type": kind, **pair}
                                 for pair in pairwise_stability(runs))
    output.mkdir(parents=True, exist_ok=True)
    versions = {"python": platform.python_version(), "numpy": np.__version__,
                "pandas": pd.__version__, "scipy": scipy.__version__, "sklearn": sklearn.__version__}
    if args.backend != "hash":
        for package in ("torch", "transformers", "sentence-transformers"):
            try:
                versions[package] = version(package)
            except PackageNotFoundError:
                versions[package] = "unknown"
    config = {"arguments": {key: str(value) if isinstance(value, Path) else value for key, value in vars(args).items()},
              "cohorts": cohorts, "audit": jobs.audit, "encoder": backend.metadata,
              "unique_texts_encoded": encoder.encoded_texts, "encoding_requests": encoder.requests,
              "shared_document_embedding_seconds": embedding_seconds,
              "versions": versions,
              "elapsed_seconds": time.perf_counter() - started,
              "paper": "https://arxiv.org/abs/2502.09667v5"}
    (output / "run_metadata.json").write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")
    (output / "summary_history.json").write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    tables = {"metrics": metrics, "assignments": assignments, "summaries": summaries,
              "stability": stability, "iteration_trace": traces}
    for name, records in tables.items():
        pd.DataFrame(records).to_csv(output / f"{name}.csv", index=False, encoding="utf-8-sig")
        (output / f"{name}.md").write_text(report(name, config), encoding="utf-8")
    write_overview(output, metrics, stability, summaries, config)
    print(f"结果写入 {output}", flush=True)
    return config


def report(name, config):
    """为每个 CSV 明示分母、分析口径和解释限制。"""
    descriptions = {
        "metrics": "每行一个口径、方法与随机种子。轮廓系数的分母为 sample_n 个统一抽样岗位；技能覆盖先按岗位技能数取比例，再对簇等权平均；标签指标分母为 classified_n，标签仅为职位名启发式，不是真值。",
        "assignments": "每行一个口径、方法、种子和参与聚类的原始矩阵 row_index；簇编号不可跨运行直接比较。",
        "summaries": "每行一个簇；size 是该运行中的簇岗位数，source_row_indices 是摘要抽取来源。skill_coverage 为簇内每个岗位中被摘要技能覆盖的比例的平均值；skill_prevalence_difference 为摘要技能的簇内减簇外出现率，以簇内技能频率加权。摘要为原始技能档案摘录，需人工阅读审核。",
        "stability": "每行一对运行；ARI/NMI 的分母为 overlap_n 个共同岗位。seed 使用全口径相同岗位；group_subsample 按描述组及 LinkedIn 编号传递闭包抽组、交集评估，初始化固定种子 42。",
        "iteration_trace": "每行一个更新；assignment_sse 是当轮分配到更新后质心的平方误差和，empty_repairs 是空簇修复数。摘要更新可能增加 SSE。",
    }
    a = config["audit"]
    return (f"# {name}\n\n{descriptions[name]}\n\n"
            f"输入 {a['input_rows']} 行，剔除缺失技能 {a['skills_missing_excluded']} 行、"
            f"其余词表外零向量 {a['other_zero_selected_skills_excluded']} 行。"
            f"当前口径岗位数：{config['cohorts']}。去重口径按 summary_group_id 保留第一条；"
            "全量口径保留重复。三个方法使用相同 719 技能、k、迭代数及随机种子。"
            "本次运行参数、模型和输入哈希见 run_metadata.json。\n\n"
            f"嵌入后端：{config['encoder']['backend']}；hash 或 --limit 只用于离线流程验证，不能用于真实结论。\n")


def main():
    """CLI 入口。"""
    run(parser().parse_args())


if __name__ == "__main__":
    main()
