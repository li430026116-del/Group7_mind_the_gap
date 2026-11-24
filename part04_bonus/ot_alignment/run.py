"""课程与岗位需求最优传输分析的可复现命令行入口。"""

import argparse
import hashlib
from importlib.metadata import version
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .analysis import CATEGORIES, SCENARIOS, analyze, load_inputs

ROOT = Path(__file__).resolve().parents[2]
INPUTS = [
    "data/processed/job_skill_binary_matrix.npz", "data/processed/job_skill_matrix_rows.csv",
    "data/processed/job_skill_matrix_columns.csv", "data/processed/job_category_labels.csv",
    "data/processed/cleaned_jobs.csv", "data/curriculum/skill_groups.csv",
    "data/curriculum/curriculum_map_final.csv",
]
COMMON = ("\n\n共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，"
          "full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。"
          "需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。"
          "供给份额分母为该情景课程—技能组映射次数之和。\n")


def write_csv(frame: pd.DataFrame, path: Path, description: str, index: bool = False) -> None:
    """每份 CSV 同时输出同名中文口径说明，保留动画所需数值精度。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=index, encoding="utf-8-sig", float_format="%.17g")
    path.with_suffix(".md").write_text(f"# {path.name}\n\n{description}{COMMON}", encoding="utf-8")


def input_hashes(root: Path) -> dict[str, str]:
    """记录只读输入的 SHA-256，检查运行前后没有改动。"""
    return {p: hashlib.sha256((root / p).read_bytes()).hexdigest() for p in INPUTS}


def export_results(data, result: dict, out: Path, dim: int, hashes: dict) -> None:
    """导出指标、缺口、过量供给、完整矩阵及动画索引。"""
    ids = data.groups.group_id.tolist()
    write_csv(result["summary"], out / "alignment_summary.csv",
              "每个样本口径 × 供给情景 × 岗位类一行。ot_distance = Σᵢⱼ Pᵢⱼ Mᵢⱼ（无量纲，越低越对齐）；"
              "direct_coverage = Σⱼ bⱼ 1[supply_countⱼ>0]，uncovered_demand 为其补数，均不是岗位达标率。"
              "share_deficit_total 为 Σ max(b−a,0)；max_marginal_error 为求解边际最大误差。")
    write_csv(result["demand"], out / "demand_by_group.csv",
              "每个样本口径、岗位类、技能组一行；同一岗位在同一组最多计一次，可同时计入多个组。"
              "demand_rate = jobs_mentioning_group / n_jobs；demand_share = 组提及次数 / 全部组提及次数。")
    write_csv(result["audit"], out / "cohort_audit.csv",
              "n_jobs 是需求率分母，包含没有命中这 27 组的岗位；jobs_with_group 为至少命中一组的岗位数；"
              "group_mentions 是需求份额分母，可大于岗位数。")
    groups = data.groups[["group_id", "display_name", "matrix_skills"]].copy()
    groups.insert(0, "group_index", np.arange(len(groups)))
    write_csv(groups, out / "group_index.csv", "动画节点索引；group_index 从 0 起；不包含推断的同义词。此表没有统计分母。")
    supplies = pd.concat([pd.DataFrame({"scenario": s, "group_id": ids, "supply_count": v, "supply_share": v / v.sum()})
                          for s, v in result["supplies"].items()], ignore_index=True)
    write_csv(supplies, out / "supply_by_group.csv",
              "supply_count 是映射到该组的课程数；一门课可以贡献多个组。required_electives 包含目录内全部选修，"
              "不施加学分和开课限制。no_foundation 只把数学、统计两个供给分量置零，其余供给和全部需求保留。")
    gaps = result["details"].sort_values(["cohort", "scenario", "job_category", "cost_rank"], kind="stable")
    write_csv(gaps, out / "gaps_by_cost.csv",
              "保留全部 27 组，按每个情景的 incoming_transport_cost = Σᵢ Pᵢⱼ Mᵢⱼ 降序；"
              "cost_share 分母是该情景的总 OT 代价。share_deficit = max(b−a,0)，share_excess = max(a−b,0)。"
              "平衡 OT 满足全部需求，故这里的代价缺口不是未满足需求量；代价也不保证仅发生在份额不足的组上。")
    excess = result["details"].query("share_excess > 1e-12").sort_values(
        ["cohort", "scenario", "job_category", "share_excess"], ascending=[True, True, True, False])
    write_csv(excess, out / "overinvestment.csv",
              "仅保留 a>b 的技能组，按 share_excess 降序。份额差的单位为 0–1；不是多余课时，也不能证明基础教育无用。")
    distance = pd.DataFrame(result["cost"], index=pd.Index(ids, name="source_group"), columns=ids)
    write_csv(distance, out / "group_distance_matrix.csv",
              f"27×27，行=供给组、列=需求组。去重且技能非缺失的全部岗位上拟合 PPMI + {dim} 维 SVD；"
              "无监督几何可包含 ambiguous/unclassified 岗位。组向量为成员技能向量等权均值后归一化。"
              "Mᵢⱼ = 1−cos，理论范围 [0,2]，对角线为 0；余弦代价不一定满足三角不等式。"
              "所有情景及 full 敏感性分析共用此矩阵；不是概率，没有份额分母。", index=True)
    manifest = []
    for (cohort, scenario, category), plan in result["plans"].items():
        relative = Path("transport") / cohort / scenario / f"{category.lower().replace(' ', '_')}.csv"
        write_csv(pd.DataFrame(plan, index=pd.Index(ids, name="source_group"), columns=ids), out / relative,
                  f"{cohort} / {SCENARIOS[scenario]} / {category}。27×27 流量矩阵 P；行=供给组，列=需求组。"
                  "单位是归一化总质量的份额，总和 1；行和等于 supply_by_group 的 a，列和等于 demand_by_group 的 b。"
                  "零供给/需求组仍保留，方便动画使用固定节点；不能解释为学生人数或课时。"
                  "以 ../../.. 为输出根目录，配合 group_distance_matrix.csv 计算 P*M；精确最优解可能不唯一。", index=True)
        row = result["summary"].query("cohort == @cohort and scenario == @scenario and job_category == @category").iloc[0]
        manifest.append({"cohort": cohort, "scenario": scenario, "job_category": category,
                         "n_jobs": int(row.n_jobs), "ot_distance": row.ot_distance,
                         "plan_csv": relative.as_posix(), "distance_csv": "group_distance_matrix.csv"})
    write_csv(pd.DataFrame(manifest), out / "transport_index.csv",
              "40 个动画方案的路径及其 OT 距离；路径相对于本表所在目录。节点顺序见 group_index.csv；"
              "所有矩阵完整保留零行、零列。Pᵢⱼ 是流量，Mᵢⱼ 是路径代价，两者不要混用。")
    metadata = {"method": "balanced exact EMD; cooccurrence PPMI SVD; cosine cost", "dim": dim,
                "seed": 42, "randomness": "none; deterministic full SVD and exact EMD",
                "cohort_sizes": result["cohort_sizes"], "input_sha256": hashes,
                "packages": {p: version(p) for p in ["numpy", "pandas", "scipy", "POT", "matplotlib"]},
                "scenarios": SCENARIOS, "geometry_cohort": "deduplicated, all classification statuses",
                "foundation_exclusion": "zero mathematics/statistics supply only; retain demand and other skill mappings",
                "elective_ceiling": "all catalog electives, no credit/availability constraints; coverage ceiling, not OT optimum"}
    (out / "run_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_report(data, result, out, dim)


def write_report(data, result: dict, out: Path, dim: int) -> None:
    """用实际结果生成适合 presentation 讲述的简短中文结论。"""
    main = result["summary"].query("cohort == 'deduplicated'").set_index(["scenario", "job_category"])
    full = result["summary"].query("cohort == 'full'").set_index(["scenario", "job_category"])
    details = result["details"].query("cohort == 'deduplicated'")
    lines = ["# 课程—岗位需求 OT 对齐：中文结论", "",
             "## 展示口径", "",
             f"本次使用 {len(data.curriculum.query('course_type == \"required\"'))} 门必修、"
             f"{len(data.curriculum.query('course_type == \"elective\"'))} 门选修和 {len(data.groups)} 个技能组。"
             f"共 {len(data.rows):,} 条岗位，排除 {int(data.rows.skills_missing.sum())} 条技能缺失；"
             f"主分析按 summary_group_id 全局保留第一条后有 {result['cohort_sizes']['deduplicated']:,} 条，"
             "再按 classified 筛选五类岗位。岗位类别是职位名正则产生的启发式标签，不是真值。", "",
             "供给沿用原型：每个课程—技能组的映射 1 算一次，不代表学分、课时或掌握程度；供给总和归一化为 1。"
             "需求率是该类岗位中提及该组至少一个技能的比例，再按 27 组的提及总和归一化。"
             "每岗每组最多计一次，同一岗位可贡献多个组；无组命中的岗位仍计入需求率分母。", "",
             "四种情景为必修、必修加全部选修，以及各自的基础课版本。基础课版本只把 mathematics、statistics 两组的供给置零后重新归一化，"
             "保留全部需求；统计课程映射到 R 的供给仍保留。它是计算口径的敏感性分析，不是删掉数学或统计课程。", "",
             f"距离使用去重且技能非缺失的所有岗位（含未分类）拟合 PPMI + {dim} 维 SVD 技能向量，再取组均值向量的余弦代价，"
             "与原型方法一致，但修正了 uint8 共现乘法的溢出。POT 的精确平衡 EMD 满足行和 a、列和 b。"
             "没有 GPU、预训练模型、下载或监督训练。OT 越低表示相对结构越接近，不是就业匹配百分比。", "",
             "## 每类岗位的对齐距离", "",
             "| 岗位 | 去重 n | 必修 | + 全部选修 | 必修：不计基础供给 | + 全部选修：不计基础供给 |",
             "|---|---:|---:|---:|---:|---:|"]
    for category in CATEGORIES:
        rows = [main.loc[(s, category)] for s in SCENARIOS]
        lines.append(f"| {category} | {int(rows[0].n_jobs)} | " + " | ".join(f"{r.ot_distance:.3f}" for r in rows) + " |")
    lines += ["", "## 选修能补到哪", "",
              "这里的覆盖是 Σ bⱼ × 1[该组至少被一门课程覆盖]，是按岗位需求加权的目录覆盖；"
              "全部选修假设可修完目录内所有选修，是宽松上限。OT 会受归一化供给结构影响，全部选修并不保证 OT 最优。", "",
              "| 岗位 | 必修覆盖 → 全部选修覆盖 | 不计基础供给：必修 → 全部选修 | 后者仍未覆盖 |",
              "|---|---:|---:|---:|"]
    for category in CATEGORIES:
        r, e, rn, en = [main.loc[(s, category)] for s in SCENARIOS]
        lines.append(f"| {category} | {r.direct_coverage:.1%} → {e.direct_coverage:.1%} | "
                     f"{rn.direct_coverage:.1%} → {en.direct_coverage:.1%} | {en.uncovered_demand:.1%} |")
    lines += ["", "## 核心缺口与相对过量供给", "",
              "以下采用“全部选修、不计数学统计供给”，按需求端传输代价 Σᵢ PᵢⱼMᵢⱼ 排序。"
              "代价缺口表示结构错配，平衡 OT 本身不会留下未满足需求。完整的份额不足 max(b−a,0) 和代价都在 gaps_by_cost.csv。", ""]
    selected = details[details.scenario == "required_electives_no_foundation"]
    for category in CATEGORIES:
        role = selected[selected.job_category == category]
        gap = role.sort_values("cost_rank").head(3)
        excess = role.query("share_excess > 1e-12").sort_values("share_excess", ascending=False).head(3)
        lines.append(f"- **{category}**：高代价需求为 " + "、".join(f"{r.display_name}（{r.incoming_transport_cost:.3f}）" for r in gap.itertuples())
                     + "；相对过量供给为 " + "、".join(f"{r.display_name}（+{r.share_excess * 100:.1f} 个百分点）" for r in excess.itertuples()) + "。")
    max_change = (main.ot_distance - full.ot_distance).abs().max()
    never = data.groups.loc[result["supplies"]["required_electives"] == 0, "display_name"].tolist()
    lines += ["", "目录层面仍完全未覆盖的技能组：" + "、".join(never) + "。可把这些组作为项目实践或课程映射复核的优先候选；仅凭本分析不能确定新增课程数。", "",
              "## 稳健性与局限", "",
              f"保留重复的全量样本为 {result['cohort_sizes']['full']:,} 条（岗位类 n 见 cohort_audit.csv），"
              f"四情景、五岗位的 OT 距离与去重结果最大绝对差为 {max_change:.4f}。"
              "全量敏感性分析固定主分析的距离矩阵，只改变需求分布；两种样本口径的全部结果和 40 个传输方案均已保存。", "",
              "PPMI 表示技能共同出现，不证明可替代、迁移方向或学习难度；余弦代价不一定满足三角不等式。"
              "平衡 OT 把总供需强制设为 1，因此无法估计绝对短缺量；最优流可能不唯一，按单条路径做动画只能表示一个最优方案。"
              "人工 0/1 映射忽略深度和课时，目录缺失不证明课堂未讲授；只观察 27 个技能组，未涵盖全部技能或软技能。"
              "招聘数据受地区、时间和岗位描述措辞影响；标题规则标签不是外部验证。基础教育价值不由招聘关键词衡量，相对过量不等于应削减课程。", "",
              "## Slides 与动画文件", "",
              "- `../figures/ot_coverage_ceiling.png`：必修与全部选修的覆盖上限，含两种基础课口径。",
              "- `../figures/ot_alignment_distance.png`：四种供给口径的 OT 距离。",
              "- `../figures/ot_gap_costs.png`：全部选修、基础课版本的前五高代价需求。",
              "- `../figures/ot_supply_excess.png`：基础课版本的相对过量供给。",
              "- `transport_index.csv`：40 个方案入口；`transport/<样本口径>/<供给情景>/<岗位>.csv` 为流量 P。",
              "- `group_distance_matrix.csv`：共用代价 M；行=供给、列=需求，节点顺序见 `group_index.csv`。",
              "", "图片均为白底、3200×1800、200 dpi；覆盖灰色，缺口橙色 #E8710A。每份 CSV 都配有同名口径说明。", ""]
    (out / "conclusions_zh.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    """解析路径和参数，计算、验证并写出可复现结果。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output-dir", type=Path, default=Path("outputs/bonus/ot_alignment"))
    parser.add_argument("--figures-dir", type=Path, default=Path("outputs/bonus/figures"))
    parser.add_argument("--dim", type=int, default=64)
    parser.add_argument("--skip-figures", action="store_true")
    parser.add_argument("--extensions", action="store_true", help="补算映射敏感性及新增一门课穷举")
    args = parser.parse_args()
    root = args.root.resolve()
    before = input_hashes(root)
    if args.extensions:
        evidence_path = "data/curriculum/curriculum_map_evidence.csv"
        before[evidence_path] = hashlib.sha256((root / evidence_path).read_bytes()).hexdigest()
    data = load_inputs(root)
    result = analyze(data, args.dim)
    out = root / args.output_dir
    export_results(data, result, out, args.dim, before)
    if args.extensions:
        from .experiments import mapping_sensitivity, single_course_search
        from .experiment_reports import export_experiments
        evidence = pd.read_csv(root / evidence_path)
        sensitivity = mapping_sensitivity(data, result, evidence)
        course = single_course_search(data, result)
        export_experiments(data, sensitivity, course, out, before)
        if not args.skip_figures:
            from .experiment_plots import make_experiment_figures
            make_experiment_figures(sensitivity, course, root / args.figures_dir)
        print(course["best"].query("cohort == 'deduplicated'")[["scenario", "k", "group_names", "mean_ot_before", "mean_ot_after"]].to_string(index=False))
    if not args.skip_figures:
        from .plots import make_figures
        make_figures(result, root / args.figures_dir)
    after = input_hashes(root)
    if args.extensions:
        after[evidence_path] = hashlib.sha256((root / evidence_path).read_bytes()).hexdigest()
    assert after == before, "只读输入发生变化"
    print(result["summary"].query("cohort == 'deduplicated'")[["scenario", "job_category", "n_jobs", "ot_distance", "direct_coverage"]].to_string(index=False))
    print(f"Saved {len(result['plans'])} transport plans to {out}")


if __name__ == "__main__":
    main()
