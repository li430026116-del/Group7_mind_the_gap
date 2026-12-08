"""汇总多种子结果、配对差值及最终簇的可读摘要。"""

import numpy as np
import pandas as pd


METRICS = (
    "silhouette_embedding_cosine", "silhouette_tfidf_cosine", "heuristic_ari", "heuristic_nmi",
    "mean_skill_coverage", "mean_skill_prevalence_difference",
)


def aggregate(records):
    """报告全部种子，避免只选择对某方法最有利的一次运行。"""
    frame = pd.DataFrame(records)
    rows, paired = [], []
    for (cohort, method), group in frame.groupby(["cohort", "method"]):
        for metric in METRICS:
            values = group[metric].dropna().to_numpy()
            rows.append({"cohort": cohort, "method": method, "metric": metric,
                         "seeds_n": len(values), "mean": float(values.mean()) if len(values) else None,
                         "std": float(values.std(ddof=1)) if len(values) > 1 else None})
    for cohort, group in frame.groupby("cohort"):
        target = group[group.method.eq("knlpmeans")].set_index("seed")
        for baseline in ("tfidf_kmeans", "embedding_kmeans"):
            base = group[group.method.eq(baseline)].set_index("seed")
            for metric in METRICS:
                differences = (target[metric] - base[metric]).dropna().to_numpy()
                if len(differences):
                    # 重采样的是配对种子，而非相关的成对稳定性观测。
                    bootstrap = np.random.default_rng(42).choice(differences, size=(2000, len(differences)), replace=True).mean(axis=1)
                    lo, hi = np.quantile(bootstrap, [0.025, 0.975])
                else:
                    lo = hi = None
                paired.append({"cohort": cohort, "baseline": baseline, "metric": metric,
                               "seeds_n": len(differences),
                               "mean_delta": float(differences.mean()) if len(differences) else None,
                               "bootstrap_low": lo, "bootstrap_high": hi})
    return rows, paired


def write_overview(output, metrics, stability, summaries, config):
    """写入可直接阅读的比较和簇摘要；所有原始结果保留用于复核。"""
    aggregate_rows, paired = aggregate(metrics)
    warning = ("此运行使用哈希后端或小样本，只验证流程，不能据此宣称 k-NLPmeans 优于 K-means。"
               if config["encoder"]["smoke_only"] or config["arguments"]["limit"] else
               "以下为无监督描述性结果。启发式类别并非真值；摘要可读性仍需人工复核。")
    common = (f"{warning}\n\n分母及数据过滤见 metrics.md。种子列表：{config['arguments']['seeds']}。"
              "均值和样本标准差跨种子计算；CI 为 2,000 次配对种子 bootstrap 的 95% 区间，"
              "仅刻画同一固定数据集上的初始化不确定性，少量种子区间不稳定，"
              "不代表岗位总体的抽样推断。六项指标均越大越好，但覆盖率高不等于摘要易读。\n")
    for name, records in (("aggregate", aggregate_rows), ("paired_deltas", paired)):
        pd.DataFrame(records).to_csv(output / f"{name}.csv", index=False, encoding="utf-8-sig")
        (output / f"{name}.md").write_text(
            f"# {name}\n\n{common}\n" + ("mean_delta = k-NLPmeans − baseline，按相同种子配对。\n" if name == "paired_deltas" else "每行一个口径、方法和指标；seeds_n 是非缺失种子数。\n"), encoding="utf-8")
    input_form = config.get("input_form", "skills")
    lines = [f"# 岗位聚类比较：{input_form}", "", common,
             "| 口径 | 方法 | 指标 | 均值 | 标准差 |", "| --- | --- | --- | --- | --- |"]
    for row in aggregate_rows:
        mean = f"{row['mean']:.4f}" if row["mean"] is not None else "NA"
        std = f"{row['std']:.4f}" if row["std"] is not None else "NA"
        lines.append(f"| {row['cohort']} | {row['method']} | {row['metric']} | {mean} | {std} |")
    lines.extend(["", "## 稳定性", "", "成对稳定性数值相关，因此仅报均值/标准差，不把所有配对当作独立样本计算置信区间。",
                  "", "| 口径 | 方法 | 扰动 | 配对数 | 平均 ARI | 标准差 |", "| --- | --- | --- | --- | --- | --- |"])
    for (cohort, method, kind), group in pd.DataFrame(stability).groupby(["cohort", "method", "type"]):
        std = group.ari.std(ddof=1) if len(group) > 1 else float("nan")
        lines.append(f"| {cohort} | {method} | {kind} | {len(group)} | {group.ari.mean():.4f} | {std:.4f} |")
    lines.extend(["", "解释方式：先看去重口径的两种共同空间轮廓系数、配对差值，再看两类稳定性；全量口径用于检查重复岗位影响。",
                  "摘要覆盖度/区分度仅为解释性代理指标。建议隐去方法名，按随机顺序请两位组员对各簇摘要的可读性、代表性和区分性分别打 1–5 分，并记录两人分歧。",
                  "若各指标相互冲突，应报告取舍，不宣称全面提升。不能用启发式标签挑选 k 或最佳种子。"])
    (output / "comparison.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    seed = config["arguments"]["seeds"][0]
    unit = "技能档案" if input_form == "skills" else "职位描述句子/行片段"
    lines = ["# 最终簇摘要", "", warning, "", f"固定展示预先指定的首个种子 {seed}；所有种子见 summaries.csv。以下文本均为{unit}原文抽取拼接。"]
    for row in summaries:
        if row["seed"] != seed:
            continue
        lines.extend(["", f"## {row['cohort']} / {row['method']} / 簇 {row['cluster']}", "",
                      f"岗位数：{row['size']}；来源矩阵行：{row['source_row_indices']}。", "", row["summary"]])
    (output / "cluster_summaries.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
