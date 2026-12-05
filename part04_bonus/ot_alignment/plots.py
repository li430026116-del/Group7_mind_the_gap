"""可直接用于 slides 的白底、灰色覆盖、橙色缺口图。"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np

from .analysis import CATEGORIES

ORANGE, GREY, INK = "#E8710A", "#A7A9AC", "#252525"


def _base(title: str, subtitle: str):
    """建立固定 16:9 白底画布。"""
    fig = plt.figure(figsize=(16, 9), facecolor="white")
    fig.text(.055, .94, title, fontsize=25, weight="bold", color=INK)
    fig.text(.055, .895, subtitle, fontsize=13, color="#555555")
    return fig


def _clean(ax):
    """精简边框，保留淡灰辅助线。"""
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0, labelcolor=INK)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#EEEEEE")


def _save(fig, folder: Path, name: str):
    """导出固定 3200×1800、200 dpi 的 PNG。"""
    fig.savefig(folder / name, dpi=200, facecolor="white")
    plt.close(fig)


def make_figures(result: dict, folder: Path) -> None:
    """绘制覆盖上限、OT 距离、主要缺口和相对过量供给四张图。"""
    folder.mkdir(parents=True, exist_ok=True)
    with plt.rc_context({"font.family": ["Microsoft YaHei", "Noto Sans SC", "DejaVu Sans"],
                         "font.size": 13, "axes.unicode_minus": False}):
        summary = result["summary"].query("cohort == 'deduplicated'")
        details = result["details"].query("cohort == 'deduplicated'")
        lookup = summary.set_index(["scenario", "job_category"])
        y = np.arange(len(CATEGORIES)) * 2.1
        fig = _base("选修最多能补到哪：岗位需求的目录覆盖上限",
                    "每类岗位各两条：必修 / 必修 + 全部选修；百分比按技能组提及次数加权")
        axes = fig.subplots(1, 2, sharey=True)
        fig.subplots_adjust(left=.16, right=.97, top=.81, bottom=.19, wspace=.12)
        for ax, suffix, title in zip(axes, ["", "_no_foundation"], ["计入全部技能供给", "数学、统计仅作基础课：不计其供给"]):
            ax.set_title(title, fontsize=16, pad=16)
            for delta, scenario, label in [(-.31, "required", "必修"), (.31, "required_electives", "+ 选修")]:
                values = np.array([lookup.loc[(scenario + suffix, c), "direct_coverage"] * 100 for c in CATEGORIES])
                ax.barh(y + delta, values, .53, color=GREY)
                ax.barh(y + delta, 100 - values, .53, left=values, color=ORANGE)
                for yy, value in zip(y + delta, values):
                    ax.text(1.5, yy, label, va="center", fontsize=11)
                    ax.text(value - 1.5, yy, f"{value:.1f}%", ha="right", va="center", fontsize=12, weight="bold")
            ax.set_xlim(0, 100)
            ax.set_xticks([0, 25, 50, 75, 100], ["0%", "25%", "50%", "75%", "100%"])
            ax.set_yticks(y, CATEGORIES)
            _clean(ax)
        axes[0].invert_yaxis()
        fig.legend(handles=[Patch(color=GREY, label="目录直接覆盖"), Patch(color=ORANGE, label="仍未覆盖")],
                   loc="lower center", bbox_to_anchor=(.5, .095), ncol=2, frameon=False)
        fig.text(.055, .045, "去重、仅 classified；27 个技能组内的相对需求。全部选修是假设可全修的目录上限，不代表岗位达标率或实际选课方案。", fontsize=12, color="#666666")
        _save(fig, folder, "ot_coverage_ceiling.png")

        fig = _base("课程投入与岗位需求：最优传输对齐距离",
                    "越低表示技能供给结构越接近需求结构；点间变化来自加入全部选修")
        axes = fig.subplots(1, 2, sharey=True, sharex=True)
        fig.subplots_adjust(left=.16, right=.96, top=.80, bottom=.21, wspace=.14)
        limit = summary.ot_distance.max() * 1.22
        for ax, suffix, title in zip(axes, ["", "_no_foundation"], ["计入全部技能供给", "数学、统计仅作基础课：不计其供给"]):
            ax.set_title(title, fontsize=16, pad=20)
            for i, category in enumerate(CATEGORIES):
                first = lookup.loc[("required" + suffix, category), "ot_distance"]
                second = lookup.loc[("required_electives" + suffix, category), "ot_distance"]
                ax.plot([first, second], [i, i], color=GREY, linewidth=3)
                ax.scatter(first, i, color=ORANGE, s=105, marker="o", zorder=3)
                ax.scatter(second, i, edgecolor=ORANGE, facecolor="white", linewidth=2, s=105, marker="D", zorder=3)
                ax.annotate(f"{first:.3f}", (first, i), xytext=(0, 15), textcoords="offset points", ha="center", fontsize=12)
                ax.annotate(f"{second:.3f}", (second, i), xytext=(0, -23), textcoords="offset points", ha="center", fontsize=12)
            ax.set_xlim(0, limit)
            ax.set_ylim(-.6, len(CATEGORIES) - .35)
            ax.set_yticks(np.arange(len(CATEGORIES)), CATEGORIES)
            ax.set_xlabel("平均传输代价（PPMI 余弦代价，无量纲）", labelpad=14)
            _clean(ax)
        axes[0].invert_yaxis()
        fig.text(.34, .11, "● 只修必修       ◇ 必修 + 全部选修", fontsize=14)
        fig.text(.055, .045, "供需分别归一化为 1；全部选修增加供给种类，也改变供给占比，因此 OT 距离不保证下降。图中不是百分比。", fontsize=12, color="#666666")
        _save(fig, folder, "ot_alignment_distance.png")

        scenario = "required_electives_no_foundation"
        selected = details[details.scenario == scenario]
        fig = _base("全部选修后，仍需高代价对齐的需求技能组",
                    "不计数学、统计供给；每类岗位显示需求端传输代价贡献最大的 5 组")
        axes = fig.subplots(2, 3)
        fig.subplots_adjust(left=.13, right=.97, top=.79, bottom=.15, wspace=.75, hspace=.60)
        maximum = selected.incoming_transport_cost.max() * 1.32
        for ax, category in zip(axes.flat, CATEGORIES):
            top = selected[selected.job_category == category].sort_values("cost_rank").head(5)
            ax.barh(np.arange(len(top)), top.incoming_transport_cost, color=ORANGE, height=.63)
            ax.set_yticks(np.arange(len(top)), top.display_name, fontsize=11)
            ax.invert_yaxis()
            ax.set_xlim(0, maximum)
            ax.set_title(category, loc="left", fontsize=15, weight="bold", pad=12)
            for i, value in enumerate(top.incoming_transport_cost):
                ax.text(value + maximum * .025, i, f"{value:.3f}", va="center", fontsize=11)
            _clean(ax)
        axes.flat[-1].axis("off")
        axes.flat[-1].text(0, .83, "如何读图", fontsize=17, weight="bold")
        axes.flat[-1].text(0, .65, "横轴 = Σᵢ 流量ᵢⱼ × 距离ᵢⱼ\n\n全部 27 组的代价之和 = OT 距离\n\n高代价表示需要从较远技能组调配\n\n这是结构差距，并非缺少的课时", va="top", fontsize=12, linespacing=1.5)
        fig.text(.055, .045, "共现接近不代表可直接迁移；平衡 OT 会强制满足所有需求。单组传输方案可能不唯一，精细路径不应作因果解释。", fontsize=12, color="#666666")
        _save(fig, folder, "ot_gap_costs.png")

        fig = _base("哪些技能组的供给占比高于岗位需求占比",
                    "不计数学、统计供给；相对过量 = max(供给占比 − 需求占比, 0)，单位：百分点")
        scenarios = ["required_no_foundation", "required_electives_no_foundation"]
        subset = details[details.scenario.isin(scenarios)]
        top_ids = subset.groupby("group_id").share_excess.max().sort_values(ascending=False).head(8)
        top_ids = top_ids[top_ids > 0].index.tolist()
        names = details.drop_duplicates("group_id").set_index("group_id").display_name
        matrices = [details[details.scenario == s].pivot(index="job_category", columns="group_id", values="share_excess").loc[CATEGORIES, top_ids].to_numpy() * 100 for s in scenarios]
        axes = fig.subplots(1, 2, sharey=True)
        fig.subplots_adjust(left=.16, right=.97, top=.79, bottom=.25, wspace=.12)
        vmax = max(m.max() for m in matrices)
        for ax, matrix, title in zip(axes, matrices, ["只修必修", "必修 + 全部选修"]):
            ax.imshow(matrix, cmap="Greys", vmin=0, vmax=max(vmax, 1), aspect="auto")
            ax.set_title(title, fontsize=17, pad=15)
            ax.set_xticks(np.arange(len(top_ids)), [names[g] for g in top_ids], rotation=38, ha="right", fontsize=11)
            ax.set_yticks(np.arange(len(CATEGORIES)), CATEGORIES)
            ax.tick_params(length=0)
            for (i, j), value in np.ndenumerate(matrix):
                ax.text(j, i, f"{value:.1f}" if value > .05 else "—", ha="center", va="center", fontsize=11,
                        color="white" if value > .55 * vmax else INK)
            for spine in ax.spines.values():
                spine.set_visible(False)
        fig.text(.055, .08, "显示两种供给口径中相对过量最大的至多 8 组；深色代表占比差更大。", fontsize=12, color="#666666")
        fig.text(.055, .045, "课程映射次数不等于学分或学习深度；相对过量不能解释为课程无用或应当削减。", fontsize=12, color="#666666")
        _save(fig, folder, "ot_supply_excess.png")
