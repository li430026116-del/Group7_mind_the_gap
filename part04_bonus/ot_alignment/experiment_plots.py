"""两张适合 slides 的实验图：白底、灰色、橙色 #E8710A。"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

from .analysis import CATEGORIES, SCENARIOS
from .experiments import COURSE_SCENARIOS
from .plots import GREY, INK, ORANGE, _base, _clean, _save


def make_experiment_figures(sensitivity: dict, course: dict, folder: Path) -> None:
    """固定 16:9、200 dpi；数值来自同一份导出结果。"""
    folder.mkdir(parents=True, exist_ok=True)
    with plt.rc_context({"font.family": ["Microsoft YaHei", "DejaVu Sans"], "font.size": 13,
                         "axes.unicode_minus": False}):
        plot_sensitivity(sensitivity, folder)
        plot_course(course, folder)


def plot_sensitivity(sensitivity: dict, folder: Path) -> None:
    """两种课表的五类 OT 扰动，加 Data Engineer 的覆盖与距离变化。"""
    summary = sensitivity["summary"].query("cohort == 'deduplicated'")
    ranks = sensitivity["rankings"].query("cohort == 'deduplicated'")
    stable = ranks[ranks.scenario.isin(COURSE_SCENARIOS)].same_as_baseline.all()
    title = "映射敏感性：完整岗位排序保持一致" if stable else "映射敏感性：部分岗位名次会交换"
    fig = _base(title, "固定 PPMI 代价与岗位需求，仅调整 9 个 medium、2 个 low 课程映射格子；OT 越低越接近")
    changed = ranks[ranks.scenario.isin(COURSE_SCENARIOS) & ~ranks.same_as_baseline]
    if len(changed):
        row = changed.iloc[0]
        detail = summary.query("scenario == @row.scenario and mapping_case == @row.mapping_case").set_index("job_category")
        fig.text(.055, .843, f"全选修、medium 置 0：Data Architect {detail.loc['Data Architect', 'ot_distance']:.4f} < "
                 f"Data Engineer {detail.loc['Data Engineer', 'ot_distance']:.4f}，末两名交换", fontsize=12, color="#555555")
    axes = fig.subplots(1, 2, sharey=True, sharex=True)
    fig.subplots_adjust(left=.16, right=.96, top=.79, bottom=.36, wspace=.15)
    styles = [("baseline", "原映射 / 全置 1", "o", "#555555", -.21),
              ("medium_0", "medium 置 0", "^", "#AAAAAA", -.07),
              ("low_0", "low 置 0", "s", "#777777", .07),
              ("medium_low_0", "两者共同置 0", "D", ORANGE, .21)]
    category_order = summary.query("scenario == 'required' and mapping_case == 'baseline'").sort_values("ot_distance").job_category.tolist()
    for ax, scenario in zip(axes, COURSE_SCENARIOS):
        lookup = summary.query("scenario == @scenario").set_index(["mapping_case", "job_category"])
        for i, category in enumerate(category_order):
            values = [lookup.loc[(case, category), "ot_distance"] for case, *_ in styles]
            ax.plot([min(values), max(values)], [i, i], color="#DDDDDD", linewidth=2)
            for (case, _, marker, color, shift), value in zip(styles, values):
                ax.scatter(value, i + shift, marker=marker, color=color, s=65, zorder=3)
        ax.set_title(SCENARIOS[scenario], fontsize=17, weight="bold", pad=15)
        ax.set_yticks(np.arange(5), category_order)
        ax.set_xlim(.15, .61)
        ax.set_ylim(4.6, -.6)
        ax.set_xlabel("OT 距离（无量纲）", labelpad=10)
        _clean(ax)
    handles = [Line2D([], [], linestyle="", marker=m, color=c, markersize=8, label=label)
               for _, label, m, c, _ in styles]
    fig.legend(handles=handles, ncol=4, frameon=False, loc="lower center", bbox_to_anchor=(.54, .255), fontsize=12)
    effect = sensitivity["de_effect"].query("cohort == 'deduplicated' and foundation == 'included'").set_index("mapping_case")
    fig.text(.055, .225, "Data Engineer 加全部选修：覆盖变化（pp） / OT 变化", fontsize=15, weight="bold", color=INK)
    labels = ["原映射 / 全置 1", "medium 置 0", "low 置 0", "两者共同置 0"]
    for i, (case, *_) in enumerate(styles):
        row = effect.loc[case]
        x = .055 + .235 * i
        fig.text(x, .173, labels[i], fontsize=12, color="#666666")
        fig.text(x, .125, f"{row.coverage_change * 100:+.1f} pp  /  {row.ot_change:+.4f}",
                 fontsize=17, weight="bold", color=ORANGE if i == 3 else INK)
    fig.text(.055, .065, "去重、仅 classified；三种置 1 与原映射完全相同。覆盖变化单位 pp = 百分点；四种情景不构成统计置信区间。", fontsize=11, color="#666666")
    fig.text(.055, .032, "完整的四种供给口径、保留重复样本复核及精确数值见 mapping_sensitivity_*.csv。", fontsize=11, color="#666666")
    _save(fig, folder, "ot_mapping_sensitivity.png")


def plot_course(course: dict, folder: Path) -> None:
    """两种基准各自最优组合的逐类前后距离；直接标注数值避免歧义。"""
    best = course["best"].query("cohort == 'deduplicated' and is_best_overall").sort_values("k").drop_duplicates("scenario").set_index("scenario")
    impacts = course["impacts"].query("cohort == 'deduplicated' and is_best_overall")
    fig = _base("新增一门课：五类岗位平均 OT 最多能降多少",
                "各基准穷举零覆盖组中的 1–3 组；五类岗位等权优化，每个选中组增加一次课程映射")
    axes = fig.subplots(1, 2, sharey=True, sharex=True)
    fig.subplots_adjust(left=.16, right=.96, top=.72, bottom=.25, wspace=.16)
    y = np.arange(5) * 1.4
    for j, (ax, scenario) in enumerate(zip(axes, COURSE_SCENARIOS)):
        winner = best.loc[scenario]
        subset = impacts.query("scenario == @scenario and k == @winner.k").set_index("job_category").loc[CATEGORIES]
        x = .16 if j == 0 else .59
        fig.text(x, .82, SCENARIOS[scenario], fontsize=17, weight="bold", color=INK)
        fig.text(x, .778, winner.group_names, fontsize=13, color="#555555")
        for offset, column, color in [(-.19, "ot_before", GREY), (.19, "ot_after", ORANGE)]:
            values = subset[column].to_numpy()
            ax.barh(y + offset, values, height=.31, color=color)
            for yy, value in zip(y + offset, values):
                ax.text(value + .007, yy, f"{value:.3f}", va="center", fontsize=11, color=INK)
        ax.set_yticks(y, CATEGORIES)
        ax.set_xlim(0, .61)
        ax.set_ylim(y[-1] + .7, -.7)
        ax.set_xlabel("OT 距离（越低越接近）", labelpad=12)
        _clean(ax)
        fig.text(x, .135, f"平均 {winner.mean_ot_before:.4f} → {winner.mean_ot_after:.4f}  "
                 f"降低 {winner.mean_ot_reduction / winner.mean_ot_before:.1%}", fontsize=16, weight="bold", color=ORANGE)
    handles = [Line2D([], [], color=c, linewidth=8, label=t) for c, t in [(GREY, "新增前"), (ORANGE, "新增后")]]
    fig.legend(handles=handles, ncol=2, frameon=False, loc="lower center", bbox_to_anchor=(.55, .18), fontsize=12)
    fig.text(.055, .07, "这是本模型下的推演，不是课程设计建议。未约束课时、课程容量或先修关系；覆盖 3 组按增加 3 次映射计算。", fontsize=12, color=INK)
    fig.text(.055, .032, "去重、仅 classified；原始课程映射，固定 PPMI 代价与需求。全部候选、每个 k 最优及全量复核见 single_course_*.csv。", fontsize=11, color="#666666")
    _save(fig, folder, "ot_single_course_comparison.png")
