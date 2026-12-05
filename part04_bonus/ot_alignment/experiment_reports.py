"""补充实验的可追溯表格与中文结论。"""

import json
from pathlib import Path

from .analysis import CATEGORIES, SCENARIOS
from .experiments import COURSE_SCENARIOS, MAPPING_CASES


def export_experiments(data, sensitivity: dict, course: dict, out: Path, hashes: dict) -> None:
    """每表配中文分母说明，并把主要发现写回主总结。"""
    from .run import write_csv

    fixed = "固定主分析 PPMI 距离矩阵及岗位需求，只改变内存中的课程映射；原始课程文件不改写。"
    descriptions = {
        "summary": "七种映射 × 四种供给 × 两种样本 × 五类岗位。distance_rank 按 OT 从近到远（1 最近）；覆盖率为 Σ b[供给>0]，不是岗位达标率。",
        "rankings": "每行情景内的五类排序，与同一样本/供给口径的 baseline 比较；minimum_adjacent_gap 是排序相邻距离最小差，不是显著性统计量。",
        "de_effect": "Data Engineer 加全部选修的影响。ot_change=选修后−必修；coverage_change 是 0–1 份额差（乘 100 得百分点）。phenomenon_holds 要求两者均严格增加（容差 1e-12）。",
        "supplies": "每种映射的课程—组供给计数及归一化份额；只修改证据表指定的 medium/low 格子，note、高置信度及未列格子保留。",
        "audit": "target_cells 是指定置信度格子数，changed_cells 是相对最终映射真正变化的格子数；没有统计分母。置 1 可能等于基准，不代表独立证据。",
    }
    for key, description in descriptions.items():
        write_csv(sensitivity[key], out / f"mapping_sensitivity_{key}.csv", fixed + description)
    descriptions = {
        "candidates": "穷举每个基准零供给组中所有 1–3 元组合。group_ids 以 | 分隔；新增课对每个选中组各加 1，供给总量由 S 变成 S+k 后归一化。mean_ot 是五类岗位算术平均，各类各占 1/5；reduction=新增前−新增后，正值为改善。每类 coverage_after 的分母是该类全部组提及数。rank_in_cohort/within_k 按各样本的均值排序。",
        "best": "每个供给基准、恰好 k 组的最优组合，仅在 deduplicated 上选择；full 评估同一个组合，不重新选择。is_best_overall 表示也达到 1–3 组范围的最佳均值；selection_ties 是去重目标值在 1e-12 内的并列数，以组 ID 字典序固定选择；runner_up_gap 是去重同 k 的次优目标差。",
        "impacts": "去重样本选出的每个 k 最优组合对五类岗位的影响，两种样本口径均报告。ot_reduction=前−后；relative_reduction=(前−后)/前；coverage_change=后−前（份额差，乘 100 得百分点）。is_best_overall 标识跨 k 的最佳组合。",
        "eligible": "分别以原始必修/必修加全部选修为基准，eligible 仅当 baseline_supply_count=0。必修下未覆盖的组可能已被某门选修覆盖；两个基准分别优化，不把新课累加两次。没有统计分母。",
    }
    for key, description in descriptions.items():
        write_csv(course[key], out / f"single_course_{key}.csv",
                  description + "固定原映射、PPMI 代价及岗位需求；这是本模型下的推演，不是课程设计建议。")
    metadata = {
        "input_sha256": hashes, "geometry": "same PPMI cost as group_distance_matrix.csv",
        "mapping_cases": {k: v[1] for k, v in MAPPING_CASES.items()},
        "sensitivity_note": "bounds are deterministic stress scenarios, not confidence intervals or global extrema",
        "single_course_objective": "arithmetic mean of five category OT distances; each category weight 1/5",
        "single_course_selection_cohort": "deduplicated", "evaluation_cohorts": ["deduplicated", "full"],
        "single_course_increment": "one count per selected group; normalize total S+k",
        "single_course_candidates": "1 to 3 groups with zero supply in each original baseline; exhaustive enumeration",
        "candidate_counts": course["candidates"].query("cohort == 'deduplicated'").groupby("scenario").size().to_dict(),
        "tie_tolerance": 1e-12, "randomness": "none", "not_course_design_advice": True,
    }
    (out / "experiments_metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_report(data, sensitivity, course, out)


def write_report(data, sensitivity: dict, course: dict, out: Path) -> None:
    """由实际结果生成排序结论、反例与新增课逐类影响。"""
    cases = ("baseline", "medium_0", "low_0", "medium_low_0")
    main_ranks = sensitivity["rankings"].query("cohort == 'deduplicated'")
    de = sensitivity["de_effect"].query("cohort == 'deduplicated' and foundation == 'included'").set_index("mapping_case")
    main_best = course["best"].query("cohort == 'deduplicated'")
    winners = main_best[main_best.is_best_overall].sort_values("k").drop_duplicates("scenario").set_index("scenario")
    primary_ranks = main_ranks[main_ranks.scenario.isin(COURSE_SCENARIOS)]
    all_rank_stable = bool(primary_ranks.same_as_baseline.all())
    phenomenon_stable = bool(de.phenomenon_holds.all())
    rank_sentence = ("五类岗位的完整远近排序在这些映射扰动下保持不变。" if all_rank_stable else
                     "五类岗位的完整远近排序对映射扰动不完全稳健，不能把原排序当作固定结论。")
    de_sentence = ("Data Engineer 加全部选修后覆盖率上升、OT 距离也变大的现象在全部映射情景下仍成立。" if phenomenon_stable else
                   "Data Engineer 加全部选修后覆盖率上升、OT 距离也变大的现象并非在全部映射情景下成立。")
    for row in primary_ranks.query("not same_as_baseline").itertuples():
        detail = sensitivity["summary"].query("cohort == 'deduplicated' and scenario == @row.scenario and mapping_case == @row.mapping_case").sort_values("ot_distance")
        rank_sentence += f" {SCENARIOS[row.scenario]}、{MAPPING_CASES[row.mapping_case][0]}时排序为：" + " < ".join(
            f"{r.job_category}（{r.ot_distance:.4f}）" for r in detail.itertuples()) + "。"
    counts = sensitivity["audit"].set_index("mapping_case")
    lines = ["# OT 补充分析：映射敏感性与新增一门课", "", "## 先说结论", "",
             rank_sentence, "", de_sentence, "", "## 固定口径与边界", "",
             "沿用主分析：27 个技能组、去重样本拟合的 PPMI + SVD 余弦代价（维数见 run_metadata.json，默认 64）、精确平衡 OT。"
             "主分析按 summary_group_id 全局保留第一条，排除 skills_missing，再取 classified；full 保留重复。"
             "岗位标签是职位名规则产生的启发式标签。各实验只变供给，代价矩阵和对应样本的需求固定。",
             "", "供给按课程—技能组映射次数计数，再归一化；覆盖率为 Σ bⱼ1[sⱼ>0]，"
             "分母为各岗位类的技能组提及总数，不是岗位达标率。全部选修仍是假设能修完目录内所有选修的宽松口径。"
             "仅使用岗位和课程映射数据，未读取或使用 data/survey/，未改动问卷预测预注册文档。",
             "", "## 1. 映射敏感性", "",
             f"证据表有 {int(counts.loc['medium_0', 'target_cells'])} 个 medium 格子、"
             f"{int(counts.loc['low_0', 'target_cells'])} 个 low 格子。分别把 medium、low 全置 0/1，"
             "再把两者共同全置 0/1，加上原映射共七个情景；只在内存副本调整。high、note 与证据表未列出的格子保持原值。",
             "", "本次所有 medium/low 原值均为 1，因此三种置 1 情景与 baseline 完全一致；实际只有四种不同映射。"
             "证据表的 note=0 格子没有 medium/low 置信度，不将其擅自变为 1。"
             "以下极端设定是确定性的压力测试，不是置信区间；OT 归一化使其也不构成所有逐格翻转组合的上下界。",
             "", "### 去重主分析：从近到远的排序", "",
             "| 映射情景 | 只修必修 | 必修 + 全部选修 |", "|---|---|---|"]
    for case in cases:
        ranks = main_ranks.query("mapping_case == @case").set_index("scenario")
        lines.append(f"| {MAPPING_CASES[case][0]} | {ranks.loc['required', 'nearest_to_farthest']} | {ranks.loc['required_electives', 'nearest_to_farthest']} |")
    lines += ["", "原映射/各置 1 情景相同。距离接近时微小扰动就可能交换名次；完整距离、覆盖率与最小相邻距离差见 mapping_sensitivity_summary.csv、mapping_sensitivity_rankings.csv。",
              "", "### Data Engineer：加全部选修的变化", "",
              "| 映射情景 | 必修 OT → 全选修 OT | OT 变化（后−前） | 必修覆盖 → 全选修覆盖 | 覆盖变化 | 现象仍成立 |",
              "|---|---:|---:|---:|---:|---|"]
    for case in cases:
        row = de.loc[case]
        lines.append(f"| {MAPPING_CASES[case][0]} | {row.required_ot:.4f} → {row.electives_ot:.4f} | {row.ot_change:+.4f} | {row.required_coverage:.1%} → {row.electives_coverage:.1%} | {row.coverage_change * 100:+.1f} 个百分点 | {'是' if row.phenomenon_holds else '否'} |")
    lines += ["", "覆盖只看某组是否有至少一门课映射；OT 还看所有组在归一化供给中的占比。"
              "新增选修会改变这些占比，因此覆盖增加与结构对齐改善不必同向。", "",
              "### 保留重复样本及不计基础供给的复核", "",
              "下面逐口径比较各映射情景与该口径的原排序；分母为七种映射（其中三种置 1 与原映射重复），不应当作为成功率。",
              "", "| 样本 | 供给口径 | 原排序仍相同的情景数 |", "|---|---|---:|"]
    for (cohort, scenario), subset in sensitivity["rankings"].groupby(["cohort", "scenario"], sort=False):
        lines.append(f"| {cohort} | {SCENARIOS[scenario]} | {int(subset.same_as_baseline.sum())}/{len(subset)} |")
    for (cohort, foundation), subset in sensitivity["de_effect"].groupby(["cohort", "foundation"], sort=False):
        failed = subset.loc[~subset.phenomenon_holds, "mapping_case"].tolist()
        lines += ["", f"- {cohort} / {'计入' if foundation == 'included' else '不计'}数学统计供给："
                  + ("Data Engineer 现象在七种映射下均成立。" if not failed else
                     "Data Engineer 现象不成立的情景为 " + "、".join(MAPPING_CASES[c][0] for c in failed) + "。")]
    lines += ["", "## 2. 新增一门课：穷举 1–3 个未覆盖技能组", "",
              "本实验使用原始最终映射，独立于上面的映射扰动。‘完全未覆盖’按当前基准定义："
              "只修必修时允许补某些选修已覆盖的组；全选修基准只允许补整个目录未覆盖的组。"
              "两种基准各自选最优组合，不把同一门新课加两次。",
              "", "一门新课映射到 k 个组时，对每组各加 1，其他组计数不变；总供给由 S 变成 S+k，再归一化。"
              "穷举 k=1、2、3 的全部组合；目标是五类岗位 OT 距离的算术平均，每类权重 1/5，不按岗位数量加权。"
              "按去重样本选择；full 只复核相同组合。1e-12 内的并列报告并列数，并以组 ID 字典序固定选择。",
              "", "| 基准 | 零覆盖组数 | 穷举组合数 | 原供给计数 S |", "|---|---:|---:|---:|"]
    for scenario in COURSE_SCENARIOS:
        eligible = course["eligible"].query("scenario == @scenario")
        candidates = course["candidates"].query("scenario == @scenario and cohort == 'deduplicated'")
        lines.append(f"| {SCENARIOS[scenario]} | {int(eligible.eligible.sum())} | {len(candidates)} | {eligible.baseline_supply_count.sum():.0f} |")
    lines += ["", "### 每个 k 的最优组合（去重主分析）", "",
              "| 基准 | k | 技能组 | 平均 OT：前 → 后 | 降幅 | 相对降幅 | 并列最优数 |", "|---|---:|---|---:|---:|---:|---:|"]
    for row in main_best.sort_values(["scenario", "k"]).itertuples():
        lines.append(f"| {SCENARIOS[row.scenario]} | {row.k} | {row.group_names} | {row.mean_ot_before:.4f} → {row.mean_ot_after:.4f} | {row.mean_ot_reduction:.4f} | {row.mean_ot_reduction / row.mean_ot_before:.1%} | {row.selection_ties} |")
    lines += ["", "### 1–3 组范围内最优组合的逐类影响", ""]
    impacts = course["impacts"].query("cohort == 'deduplicated' and is_best_overall")
    for scenario in COURSE_SCENARIOS:
        winner = winners.loc[scenario]
        lines += [f"**{SCENARIOS[scenario]}**：{winner.group_names}；平均 OT {winner.mean_ot_before:.4f} → {winner.mean_ot_after:.4f}。",
                  "", "| 岗位 | OT 前 → 后 | OT 降幅 | 相对降幅 | 覆盖前 → 后 |", "|---|---:|---:|---:|---:|"]
        for row in impacts.query("scenario == @scenario and k == @winner.k").itertuples():
            lines.append(f"| {row.job_category} | {row.ot_before:.4f} → {row.ot_after:.4f} | {row.ot_reduction:+.4f} | {row.relative_reduction:+.1%} | {row.coverage_before:.1%} → {row.coverage_after:.1%} |")
        full = course["best"].query("scenario == @scenario and cohort == 'full' and k == @winner.k").iloc[0]
        lines += ["", f"保留重复样本，仍使用上述去重样本选出的组合：平均 OT {full.mean_ot_before:.4f} → {full.mean_ot_after:.4f}，"
                  f"降低 {full.mean_ot_reduction:.4f}（{full.mean_ot_reduction / full.mean_ot_before:.1%}）；"
                  f"在 full 所有候选中排第 {full.rank_in_cohort}。", ""]
        if full.rank_in_cohort != 1:
            full_optimum = course["candidates"].query("scenario == @scenario and cohort == 'full' and rank_in_cohort == 1").iloc[0]
            lines += [f"作为复核，full 自身最优组合为 {full_optimum.group_names}，平均 OT {full_optimum.mean_ot_after:.4f}，"
                      f"仅比上述组合低 {full.mean_ot_after - full_optimum.mean_ot_after:.6f}。改善方向仍成立，但具体最优组合受重复岗位权重影响。", ""]
    lines += ["### 解释限制", "",
              "**这是本模型下的推演，不是课程设计建议。** 搜索只在 27 组、现有课程映射和固定共现几何下找组合；"
              "不检验这些组能否合成一门合理课程，也没有课程容量、课时、学分、师资、先修关系或真实学习效果。"
              "k=3 会比 k=1 增加更多映射计数，因此跨 k 的优势同时包含了供给总计数假设，不能解释为等课时下的教学收益。"
              "最优值来自同一招聘样本上的枚举，full 与去重样本重叠，不是独立外部验证；也未联合优化映射不确定性。"
              "PPMI 共现不证明技能可替代，余弦代价不一定满足三角不等式。",
              "", "## 产物与复现", "",
              "- `mapping_sensitivity_*.csv`：全部情景指标、排序、Data Engineer 现象判定、供给与改动审计。",
              "- `single_course_candidates.csv`：全部候选及五类岗位结果；可复核全局最优，而非只给贪心搜索结果。",
              "- `single_course_best.csv`、`single_course_impacts.csv`：每个 k 最优及逐类影响；`single_course_eligible.csv`：候选资格。",
              "- `experiments_metadata.json`：输入哈希、搜索范围、目标与并列规则；每份 CSV 配同名中文说明。",
              "- `../figures/ot_mapping_sensitivity.png`：映射敏感性；`../figures/ot_single_course_comparison.png`：新增前后。白底、灰色和 #E8710A，3200×1800，200 dpi。",
              "", "```powershell", ".venv/Scripts/python.exe -m part04_bonus.ot_alignment.run --extensions",
              ".venv/Scripts/python.exe -m pytest -q", "```", ""]
    (out / "robustness_and_course_zh.md").write_text("\n".join(lines), encoding="utf-8")
    overview = ["", "## 补充：映射敏感性与新增一门课", "", rank_sentence, "", de_sentence, ""]
    for scenario in COURSE_SCENARIOS:
        row = winners.loc[scenario]
        overview += [f"- {SCENARIOS[scenario]}：新增课覆盖 {row.group_names} 时，五类岗位等权平均 OT "
                     f"从 {row.mean_ot_before:.4f} 降至 {row.mean_ot_after:.4f}（降低 {row.mean_ot_reduction / row.mean_ot_before:.1%}）。"]
    overview += ["", "新增课对每组各贡献一次映射后重新归一化。**这只是本模型下的推演，不是课程设计建议。** "
                 "逐类变化、每个 k 的最优解、全量复核及口径限制见 [补充中文总结](robustness_and_course_zh.md)。", ""]
    path = out / "conclusions_zh.md"
    original = path.read_text(encoding="utf-8").split("\n## 补充：映射敏感性与新增一门课")[0]
    path.write_text(original.rstrip() + "\n" + "\n".join(overview), encoding="utf-8")
