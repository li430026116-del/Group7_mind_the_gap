"""跨输入配对差值、簇匹配和人工盲评材料；不把代理指标当可读性结论。"""

import json

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.metrics import adjusted_rand_score

from .reporting import METRICS


def paired_contrasts(results):
    """先按输入计算同种子方法差，再计算描述减技能的交互差。"""
    rows = []
    measures = (*METRICS, "silhouette_skill_anchor_cosine")
    frames = {form: pd.DataFrame(result["metrics"]) for form, result in results.items()}
    keys = ["cohort", "seed"]
    deltas = {}
    for form, frame in frames.items():
        target = frame[frame.method.eq("knlpmeans")].set_index(keys)
        for baseline in ("embedding_kmeans", "tfidf_kmeans"):
            base = frame[frame.method.eq(baseline)].set_index(keys)
            if target.index.duplicated().any() or base.index.duplicated().any() or set(target.index) != set(base.index):
                raise ValueError("Missing or duplicate paired seed")
            delta = target[list(measures)].subtract(base[list(measures)])
            deltas[form, baseline] = delta
            for (cohort, seed), item in delta.iterrows():
                rows.extend({"contrast": form, "cohort": cohort, "seed": seed, "baseline": baseline,
                             "metric": metric, "delta": item[metric]} for metric in measures)
    for baseline in ("embedding_kmeans", "tfidf_kmeans"):
        left, right = deltas["descriptions", baseline], deltas["skills", baseline]
        if set(left.index) != set(right.index):
            raise ValueError("Input forms must use the same cohort and seed keys")
        for (cohort, seed), item in left.subtract(right).iterrows():
            rows.extend({"contrast": "descriptions_minus_skills", "cohort": cohort, "seed": seed,
                         "baseline": baseline, "metric": metric, "delta": item[metric]} for metric in measures)
    aggregate = []
    for key, group in pd.DataFrame(rows).groupby(["contrast", "cohort", "baseline", "metric"]):
        values = group.sort_values("seed").delta.dropna().to_numpy()
        if len(values):
            bootstrap = np.random.default_rng(42).choice(values, (2000, len(values)), replace=True).mean(axis=1)
            low, high = np.quantile(bootstrap, [.025, .975])
        else:
            low = high = None
        aggregate.append({**dict(zip(["contrast", "cohort", "baseline", "metric"], key)),
                          "seeds_n": len(values), "mean_delta": float(values.mean()) if len(values) else None,
                          "bootstrap_low": low, "bootstrap_high": high})
    return rows, aggregate


def matched_clusters(result, form):
    """以岗位交集最大化匹配簇编号，再比较摘要来源与实际文字。"""
    assignment = pd.DataFrame(result["assignments"])
    summaries = pd.DataFrame(result["summaries"])
    records = []
    for (cohort, seed), run in assignment.groupby(["cohort", "seed"]):
        target = run[run.method.eq("knlpmeans")].set_index("row_index").cluster
        for baseline in ("embedding_kmeans", "tfidf_kmeans"):
            base = run[run.method.eq(baseline)].set_index("row_index").cluster.reindex(target.index)
            if base.isna().any():
                raise ValueError("Cannot match unpaired cluster assignments")
            contingency = pd.crosstab(target, base)
            left, right = linear_sum_assignment(-contingency.to_numpy())
            ari = adjusted_rand_score(target, base)
            matched = contingency.to_numpy()[left, right].sum() / len(target)
            for i, j in zip(left, right):
                a, b = int(contingency.index[i]), int(contingency.columns[j])
                run_summaries = summaries[summaries.cohort.eq(cohort) & summaries.seed.eq(seed)]
                sa = run_summaries[run_summaries.method.eq("knlpmeans") & run_summaries.cluster.eq(a)].iloc[0]
                sb = run_summaries[run_summaries.method.eq(baseline) & run_summaries.cluster.eq(b)].iloc[0]
                sources_a, sources_b = set(json.loads(sa.source_row_indices)), set(json.loads(sb.source_row_indices))
                records.append({"input_form": form, "cohort": cohort, "seed": seed, "baseline": baseline,
                                "knlpmeans_cluster": a, "baseline_cluster": b, "overlap_n": int(contingency.iloc[i, j]),
                                "partition_ari": ari, "matched_assignment_fraction": matched,
                                "same_source_set": sources_a == sources_b,
                                "source_jaccard": len(sources_a & sources_b) / len(sources_a | sources_b),
                                "same_summary_text": sa.summary == sb.summary,
                                "knlpmeans_summary_words": sa.summary_words, "baseline_summary_words": sb.summary_words})
    return records


def blind_review(output, results, first_seed):
    """预先固定首种子去重簇，随机隐去方法名并给两位评阅者留空。"""
    from .paired import write_jsonl, write_table

    selected = [{"input_form": form, **r} for form, result in results.items() for r in result["summaries"]
                if r["cohort"] == "deduplicated" and r["seed"] == first_seed]
    order = np.random.default_rng(42).permutation(len(selected))
    scores, key, contexts = [], [], []
    documents = {}
    for form in results:
        with (output / form / "artifacts/documents.jsonl").open(encoding="utf-8") as stream:
            documents[form] = {r["row_index"]: r["effective_text"] for r in map(json.loads, stream)}
    for number, pos in enumerate(order, 1):
        r = selected[pos]
        item = f"R{number:03d}"
        key.append({"item": item, **{k: r[k] for k in ("input_form", "cohort", "method", "seed", "cluster")}})
        for reviewer in ("A", "B"):
            scores.append({"item": item, "reviewer": reviewer, "input_form": r["input_form"], "summary": r["summary"],
                           "readability_1_to_5": None, "representativeness_1_to_5": None,
                           "distinctiveness_1_to_5": None, "comments": ""})
        assigned = [a["row_index"] for a in results[r["input_form"]]["assignments"]
                    if all(a[k] == r[k] for k in ("cohort", "method", "seed", "cluster"))]
        sampled = np.random.default_rng(42).choice(sorted(assigned), min(3, len(assigned)), replace=False)
        contexts.append({"item": item, "summary": r["summary"], "size": r["size"],
                         "sampled_member_texts": [documents[r["input_form"]][int(i)] for i in sampled]})
    write_table(output, "blind_review", scores, "每个首种子去重簇由 A/B 各独立打分，空白表示未评。1=差、3=可用、5=好；可读性看简洁与重复，代表性结合 blind_contexts.jsonl 的三个固定抽样成员，区分性比较同 input_form 的其他卡片。不要向评分者提供 blind_key.csv。两输入本身无法盲化；这是方法名盲评。")
    write_table(output, "blind_key", key, "每行一个盲评卡片的真实方法与簇编号；仅在两人完成独立评分后解盲。")
    write_jsonl(output / "blind_contexts.jsonl", contexts)


def write_paired_reports(output, results, config):
    """生成谨慎的数值结论草稿和完整证据，正式解读等待 GPU 和人工阅读。"""
    from .paired import write_table

    raw, aggregate = paired_contrasts(results)
    common = ("skills/descriptions 的 delta = k-NLPmeans − baseline；descriptions_minus_skills 是两种 delta 按同种子相减。"
              "每个口径、基线、指标报告全部预设种子。2,000 次种子配对 bootstrap，95% 区间仅描述固定样本初始化差异；五种子不支持强总体推断。"
              "两输入各自的嵌入/文本 TF-IDF 几何不同，不直接比较原始轮廓值；交互差同样只作描述。skill_anchor 的参考空间跨输入不变。"
              "描述含额外职责、公司与标题内容，无法把差异单独归因于长度；技能代理的抽取单元不同，其交互差不构成可读性证据。")
    write_table(output, "input_form_seed_deltas", raw, "每行种子×口径×基线×指标×对比。\n\n" + common)
    write_table(output, "input_form_deltas", aggregate, "每行多种子均值与区间，seeds_n 是非缺失配对数。\n\n" + common)
    matches = [r for form, result in results.items() for r in matched_clusters(result, form)]
    write_table(output, "matched_clusters", matches, "每行最大岗位交集匹配后的一对簇；分母为该口径岗位，partition_ari 和 matched_assignment_fraction 是整次运行指标，在该次各行重复，不可重复计数。来源相同不等于句子或顺序相同，另报 same_summary_text。")
    blind_review(output, results, config["arguments"]["seeds"][0])
    warning = ("本次为离线哈希或小样本验证；不能判断任何输入上 k-NLPmeans 的真实优势。"
               if config["smoke_only"] else "本次真实嵌入数值已完成；人工盲评尚未完成，不能把代理指标写成可读性优势。")
    lines = ["# 输入形式配对实验：结果与待核查结论", "", warning, "",
             "当前回答：旧 qwen_k8 在技能清单上没有明确综合优势；新配对实验须以两输入在同一固定 revision 下的结果为依据。"
             "是否在长描述上更有价值，必须同时检查相对嵌入 K-means 的质量、稳定性、实际摘要及额外成本。", "",
             "| 输入/交互 | 去重指标 | 相对嵌入基线 Δ | 95% 配对区间 |",
             "| --- | --- | ---: | --- |"]
    for row in aggregate:
        if row["cohort"] == "deduplicated" and row["baseline"] == "embedding_kmeans":
            value = "NA" if row["mean_delta"] is None else f"{row['mean_delta']:.6f}"
            interval = "NA" if row["bootstrap_low"] is None else f"[{row['bootstrap_low']:.6f}, {row['bootstrap_high']:.6f}]"
            lines.append(f"| {row['contrast']} | {row['metric']} | {value} | {interval} |")
    lines.extend(["", common, "", "## 为什么可能不同", "",
                  "技能档案本身已结构化，选择几个中心档案可能与均值中心相近；描述句子有职责和上下文，可能提供更有区分力的摘要质心。"
                  "这只是待检验机制。描述也含重复公司/招聘模板，中心句可能选中泛话，且定期摘要后的均值更新可能消除改变。"
                  "检查 matched_clusters.csv 的来源重合和划分 ARI，并对照 summary_history.json 与 iteration_trace.csv。", "",
                  "## 完成结论的固定顺序", "",
                  "1. 先看去重的两个共同评价空间与跨输入 skill_anchor；重点是相对 embedding_kmeans，而非只赢过 TF-IDF。",
                  "2. 看同种子差值方向、种子与组抽样稳定性，再检查 full 的重复敏感性；不要把多个相关配对当独立复现。",
                  "3. 两人独立完成 blind_review.csv，结合成员原文检查简洁、代表性与区分性；随后解盲并记录分歧。",
                  "4. 结合逐文本截断、模板句、簇大小和计算成本解释。仅一个空间改善或指标冲突时写清取舍；"
                  "若质量和阅读均无可靠改善，明确写“两种输入均未显示 k-NLPmeans 的额外价值”。",
                  "5. 只有描述上的数值与人工阅读证据一致更好，才写“在本次描述适配上更有价值”；"
                  "说明它同时改变了信息内容与摘要单元，不能证明纯粹的文本长度因果效应。", "",
                  "旧 qwen_k8 的 revision 缺失，不能视作同模型版本的严格配对；原结果只作历史背景。"
                  "新运行未选择最佳种子、未调 k、未据结果改句子过滤。原始描述中的职位名回声使标签指标具有额外偏差。", "",
                  "复现：protocol.json、run_metadata.json、cohorts.csv、sampling.csv、artifact_manifest.json；"
                  "每种输入的 artifacts/ 保留文档/句子/摘要向量、文本、词表与 TF-IDF，仅本地保存，不提交缓存。"])
    (output / "review_summary_zh.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
