"""Plot frozen Chapter 5 results without rerunning any statistical analysis.

Run from any directory: python report_figures/make_figures.py
Dependencies: matplotlib, numpy, pandas. All analytical inputs are explicitly
allowlisted below. Binning saved draws is used only to draw histograms; no OT,
bootstrap, random curriculum, permutation, CI, p value or effect is recomputed.
Two-column figures have a native width of 6.0 inches and 9-10 pt embedded text.
The curriculum map uses an A4 landscape page for course codes plus short names.
For a different LaTeX text width, --width-in accepts 0.9 * textwidth in inches
so the inserted figure retains its native point sizes. Default: 6.0 inches.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "out"
BASE = ROOT / "outputs/submission/03_fit"
SOURCES = {
    "supply": BASE / "ot/supply_by_group.csv",
    "demand": BASE / "ot/demand_by_group.csv",
    "alignment": BASE / "ot/alignment_summary.csv",
    "intervals": BASE / "ot/bootstrap_intervals.csv",
    "random_summary": BASE / "ot/random_curricula.csv",
    "random_draws": BASE / "ot/random_curricula_draws.csv",
    "course_best": BASE / "ot/course_best.csv",
    "course_impacts": BASE / "ot/course_impacts.csv",
    "mapping": BASE / "survey/market_12_literal_mapping.csv",
    "survey": BASE / "survey/survey_results.json",
    "permutations": BASE / "survey/main_permutations.csv",
    "curriculum": ROOT / "data/curriculum/curriculum_map_final.csv",
}
# Deep teal identifies our profiles; references are always neutral grey.
OUR_COLOR = "#176B70"
REFERENCE_COLOR = "#777777"
HISTOGRAM_COLOR = "#B8B8B8"
ELECTIVE_COLOR = "#91B4B1"
# Muted role colors are confined to labels in comparisons across roles.
ROLE_COLORS = {
    "Data Analyst": "#506A7D",
    "Data Scientist": "#607B69",
    "Data Engineer": "#926C5F",
    "ML Engineer": "#7F6B87",
    "Data Architect": "#8B7D53",
}
STUDENT_COLOR, MARKET_COLOR = OUR_COLOR, REFERENCE_COLOR
# Requested display annotation, supplied in the revision; no effect recalculated.
OT_INCREASE_LABEL = "+3.8%"
COURSE_SHORT_NAMES = {
    "COMP1023": "C programming",
    "MATH1003": "Linear algebra",
    "MATH1123": "Calculus",
    "COMP2013": "Object-oriented programming",
    "DS1023": "Maths for data science",
    "MATH2003": "Discrete structures",
    "COMP2003": "Data structures & algorithms",
    "DS2043": "Data processing I",
    "DS2053": "Probability & maths statistics",
    "COMP3013": "Database systems",
    "DS3043": "Data processing II",
    "STAT2013": "Regression",
    "COMP3023": "Algorithm design & analysis",
    "OR4023": "Optimization",
    "STAT4073": "Data mining",
    "DS4023": "Machine learning",
    "COMP4163": "Neural nets & deep learning",
    "UCAI1003": "AI literacy",
    "AI3133": "Natural language processing",
    "COMP3033": "Operating systems",
    "COMP3063": "Software engineering",
    "COMP3083": "Numerical computation",
    "COMP3103": "Design patterns",
    "COMP3123": "Software testing",
    "COMP4023": "Computer & network security",
    "COMP4053": "Database implementation",
    "COMP4073": "Distributed computing",
    "COMP4113": "Vision & pattern recognition",
    "COMP4223": "Deep learning for vision",
    "DS2033": "Linux systems & programming",
    "DS3063": "Computational stats & programming",
    "DS4033": "Text mining & analytics",
    "DS4073": "Data visualization",
    "DS4083": "Big data analytics",
    "DS4093": "Recommender systems",
    "MATH1163": "Advanced calculus",
    "STAT3003": "Survey sampling",
    "STAT3033": "Bayesian statistics",
    "STAT3073": "Statistical computing",
    "STAT4003": "Experimental design",
    "STAT4013": "Multivariate analysis",
    "STAT4043": "Categorical data analysis",
    "STAT4063": "Time series analysis",
}
Q3_MAPPING = {
    "python": ("工具:Python", "Python"),
    "sql": ("工具:SQL", "SQL"),
    "r": ("工具:R", "R"),
    "excel": ("工具:Excel", "Excel"),
    "tableau": ("工具:Tableau", "Tableau"),
    "aws": ("工具:AWS云服务", "AWS"),
    "spark": ("工具:Spark/Pyspark", "Spark / PySpark"),
    "machine learning": ("方法:机器学习", "Machine learning"),
    "deep learning": ("方法:深度学习", "Deep learning"),
    "statistical analysis": ("方法:统计", "Statistical analysis"),
    "communication": ("通用能力:沟通", "Communication"),
    "project management": ("通用能力:项目管理", "Project management"),
}


def configure():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9.5,
        "axes.labelsize": 9.5, "xtick.labelsize": 9, "ytick.labelsize": 9,
        "legend.fontsize": 9, "axes.titlesize": 9.5,
        "pdf.fonttype": 42, "ps.fonttype": 42, "axes.linewidth": 0.65,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.axisbelow": True, "grid.color": "#E8E8E8",
        "grid.linewidth": 0.5, "savefig.facecolor": "white",
        "text.color": "#252525", "axes.labelcolor": "#252525",
    })


def style(ax, axis="x"):
    ax.grid(axis=axis)
    ax.tick_params(length=3, width=0.6)


def save(fig, name):
    # Do not tight-crop: preserve the explicitly specified physical page sizes.
    fig.savefig(OUT / name, metadata={
        "Title": "", "Author": "", "Creator": "Frozen-result figure script",
        "CreationDate": None, "ModDate": None,
    })
    plt.close(fig)


def role_label(role):
    return role.replace(" ", "\n", 1)


def color_role_labels(ax, order):
    for tick, role in zip(ax.get_yticklabels(), order):
        tick.set_color(ROLE_COLORS[role])


def plot_fit(d, order, width, numbers):
    fig = plt.figure(figsize=(width, 4.5))
    gs = fig.add_gridspec(1, 2, left=.15, right=.96, bottom=.17, top=.91,
                          width_ratios=[1, 1.18], wspace=.82)
    ax = fig.add_subplot(gs[0])
    req = d["alignment"].query("cohort == 'deduplicated' and scenario == 'required'").set_index("job_category")
    ci = d["intervals"].set_index("job_category")
    numbers.extend(["fig_fit.pdf", "Sources: ot/alignment_summary.csv; ot/bootstrap_intervals.csv; ot/random_curricula.csv; ot/random_curricula_draws.csv",
                    "OT cohort=deduplicated; required; 300 bootstrap draws; 95% intervals (read from saved table)",
                    "Role | required OT | 95% lower | 95% upper"])
    for y, role in enumerate(order):
        x, lo, hi = req.loc[role, "ot_distance"], ci.loc[role, "lower95"], ci.loc[role, "upper95"]
        assert ci.loc[role, "draws"] == 300
        ax.errorbar(x, y, xerr=[[x-lo], [hi-x]], fmt="o", color=OUR_COLOR,
                    markersize=5, capsize=3, linewidth=1.4)
        ax.text(hi+.012, y, f"{x:.3f}", va="center", fontsize=9)
        numbers.append(f"{role} | {x:.6f} | {lo:.6f} | {hi:.6f}")
    ax.set(yticks=range(5), yticklabels=[role_label(r) for r in order],
           ylim=(4.6, -.6), xlim=(.20, .64), xlabel="OT distance (unitless)")
    ax.set_xticks([.2, .4, .6])
    color_role_labels(ax, order)
    style(ax)
    rand = d["random_summary"].query("scenario == 'no_foundation'").set_index("job_category")
    draws = d["random_draws"].query("scenario == 'no_foundation'")
    rgs = gs[1].subgridspec(5, 1, hspace=.55)
    numbers.extend(["Random benchmark: no_foundation; mathematics/statistics removed; 2,000 saved draws per role",
                    "Role | observed OT | random curricula farther (%)"])
    for y, role in enumerate(order):
        a = fig.add_subplot(rgs[y])
        vals = draws.loc[draws.job_category.eq(role), "ot_distance"]
        row = rand.loc[role]
        assert len(vals) == row.trials == 2000
        a.hist(vals, bins=np.linspace(0, .8, 41), color=HISTOGRAM_COLOR,
               edgecolor="white", linewidth=.45)
        a.axvline(row.observed, color=OUR_COLOR, lw=1.6, linestyle="--")
        a.set(xlim=(0, .8), ylim=(0, 650), yticks=[0, 600], xticks=[0, .4, .8])
        a.tick_params(axis="y", labelsize=9, pad=1, length=2)
        a.text(.015, .78, role, color=ROLE_COLORS[role], fontsize=9, transform=a.transAxes,
               bbox={"facecolor": "white", "alpha": .88, "edgecolor": "none", "pad": .5})
        a.text(.985, .78, f"{row.better_than_random_percent:.1f}%", ha="right", fontsize=9,
               transform=a.transAxes, bbox={"facecolor": "white", "alpha": .88, "edgecolor": "none", "pad": .5})
        a.grid(axis="x")
        if y < 4:
            a.tick_params(axis="x", labelbottom=False)
        else:
            a.set_xlabel("OT distance (unitless)")
        numbers.append(f"{role} | {row.observed:.6f} | {row.better_than_random_percent:.2f}")
    numbers.append("Displayed random farther (%; one decimal): " + "; ".join(
        f"{role}={rand.loc[role, 'better_than_random_percent']:.1f}%" for role in order))
    fig.text(.555, .53, "Random draws (count)", rotation=90, va="center", fontsize=9)
    fig.legend(handles=[Patch(facecolor=HISTOGRAM_COLOR, label="Random (2,000/role)"),
                        Line2D([], [], color=OUR_COLOR, ls="--", label="Our curriculum"),
                        Line2D([], [], color="none", label="% random farther")],
               loc="lower center", bbox_to_anchor=(.52, .001), frameon=False,
               ncol=3, columnspacing=.75, handletextpad=.4, handlelength=1.3)
    save(fig, "fig_fit.pdf")


def plot_electives(d, order, width, numbers):
    fig = plt.figure(figsize=(width, 4.5))
    gs = fig.add_gridspec(1, 2, left=.105, right=.99, top=.91, bottom=.13,
                          width_ratios=[.85, 1.15], wspace=.95)
    left = gs[0].subgridspec(2, 1, hspace=.68)
    de = d["alignment"].query("cohort == 'deduplicated' and job_category == 'Data Engineer'").set_index("scenario")
    scenarios = ["required", "required_electives"]
    cov = [de.loc[s, "direct_coverage"] * 100 for s in scenarios]
    ot = [de.loc[s, "ot_distance"] for s in scenarios]
    for pos, (values, label, limits, fmt) in enumerate([
        (cov, "Direct coverage (%)", (0, 100), ".1f"),
        (ot, "OT distance (unitless)", (.45, .55), ".3f"),
    ]):
        ax = fig.add_subplot(left[pos])
        ax.plot([0, 1], values, "o-", color=OUR_COLOR, lw=1.4, markersize=5)
        for x, val in enumerate(values):
            ax.annotate(format(val, fmt) + ("%" if pos == 0 else ""), (x, val),
                        xytext=(0, 7), textcoords="offset points", ha="center", fontsize=9)
        ax.set(xticks=[0, 1], xticklabels=["Required", "+ all\nelectives"],
               xlim=(-.35, 1.35), ylim=limits, ylabel=label)
        style(ax, "y")
        if pos == 0:
            fig.text(.105, .975, "Data Engineer", va="top", fontsize=9)
        else:
            ax.set_yticks([.45, .50, .55])
            ax.text(.5, .86, OT_INCREASE_LABEL, transform=ax.transAxes,
                    ha="center", color=OUR_COLOR, fontsize=9.5)
    numbers.extend(["", "fig_electives.pdf", "Sources: ot/alignment_summary.csv; ot/course_best.csv; ot/course_impacts.csv",
                    "OT cohort=deduplicated; baseline course addition to required courses",
                    "Data Engineer | scenario | direct coverage (%) | OT distance",
                    f"Data Engineer | required | {cov[0]:.6f} | {ot[0]:.6f}",
                    f"Data Engineer | required_electives | {cov[1]:.6f} | {ot[1]:.6f}",
                    f"Data Engineer displayed OT increase: {OT_INCREASE_LABEL}; point labels: 0.495 -> 0.514",
                    "Best added course: spark + etl_pipelines + big_data",
                    "Role | before OT | after OT | reduction (%)"])
    best = d["course_best"].set_index("case").loc["baseline"]
    assert best.groups == "spark|etl_pipelines|big_data"
    impact = d["course_impacts"].query("case == 'baseline'").set_index("job_category")
    ax = fig.add_subplot(gs[1])
    for y, role in enumerate(order):
        row = impact.loc[role]
        ax.plot([row.after, row.before], [y, y], c=OUR_COLOR, lw=1.6)
        ax.plot(row.before, y, marker="o", ms=5, mfc="white", mec=REFERENCE_COLOR, mew=1.4)
        ax.plot(row.after, y, marker="o", ms=5, mfc=OUR_COLOR, mec=OUR_COLOR)
        ax.text(row.before+.017, y, f"-{row.reduction_percent:.1f}%", va="center", fontsize=9)
        numbers.append(f"{role} | {row.before:.6f} | {row.after:.6f} | {row.reduction_percent:.6f}")
    ax.set(yticks=range(5), yticklabels=[role_label(r) for r in order], ylim=(4.6, -.6),
           xlim=(.16, .72), xlabel="OT distance (unitless)", xticks=[.2, .4, .6])
    style(ax)
    color_role_labels(ax, order)
    ax.legend(handles=[Line2D([], [], marker="o", ls="none", mfc="white", mec=REFERENCE_COLOR, label="Before"),
                       Line2D([], [], marker="o", ls="none", color=OUR_COLOR, label="After")],
              frameon=False, loc="lower left", bbox_to_anchor=(-.25, 1.005), ncol=2,
              columnspacing=.7, handletextpad=.35)
    save(fig, "fig_electives.pdf")


def plot_students(d, width, numbers):
    fig = plt.figure(figsize=(width, 5.6))
    gs = fig.add_gridspec(1, 2, left=.235, right=.955, top=.91, bottom=.18,
                          width_ratios=[1, 1], wspace=.48)
    market = d["mapping"].sort_values("percent_all_jobs", ascending=False)
    survey = d["survey"]
    assert set(market.canonical_skill) == set(Q3_MAPPING)
    ax = fig.add_subplot(gs[0])
    labels = []
    numbers.extend(["", "fig_students.pdf", "Sources: survey/market_12_literal_mapping.csv; survey/survey_results.json; survey/main_permutations.csv",
                    "Left: all 36 questionnaire respondents; market percentages use all jobs; literal skill mapping",
                    "Skill | selected in student top three (%) | job mention (%)"])
    for y, row in enumerate(market.itertuples()):
        q3, display = Q3_MAPPING[row.canonical_skill]
        val = survey["q3_percent"][q3]
        labels.append(display.replace(" ", "\n", 1) if len(display) > 15 else display)
        ax.plot([val, row.percent_all_jobs], [y, y], color="#CECECE", lw=1)
        ax.plot(row.percent_all_jobs, y, "s", ms=4.5, color=MARKET_COLOR)
        ax.plot(val, y, "o", ms=4.5, color=STUDENT_COLOR)
        numbers.append(f"{display} | {val:.6f} | {row.percent_all_jobs:.6f}")
    ax.set(yticks=range(12), yticklabels=labels, ylim=(11.65, -.65), xlim=(0, 52),
           xticks=[0, 25, 50], xlabel="Respondents / jobs (%)")
    ax.tick_params(axis="y", pad=4)
    style(ax)
    fig.legend(handles=[Line2D([], [], marker="o", ls="none", color=STUDENT_COLOR, label=f"Student top 3 (n={survey['n']})"),
                        Line2D([], [], marker="s", ls="none", color=MARKET_COLOR, label="Job mentions"),
                        Line2D([], [], color=OUR_COLOR, ls="--", label="Observed T")],
               frameon=False, loc="upper center", bbox_to_anchor=(.5, 1.0), ncol=3,
               columnspacing=.9, handlelength=1.2, handletextpad=.4)
    ax = fig.add_subplot(gs[1])
    test = survey["tests"]["main"]
    assert len(d["permutations"]) == test["permutations"] == 10000
    ax.hist(d["permutations"]["T"], bins=np.linspace(0, .16, 33), color=HISTOGRAM_COLOR, edgecolor="white", linewidth=.45)
    ax.axvline(test["T"], color=OUR_COLOR, lw=1.5, linestyle="--")
    ax.set(xlim=(0, .16), ylim=(0, 1250), xlabel="Test statistic T\n(unitless)", ylabel="Permutations (count)",
           xticks=[0, .08, .16], yticks=[0, 200, 400, 600, 800, 1000, 1200])
    style(ax, "y")
    ax.text(.04, .96, f"Observed T = {test['T']:.4f}\np = {test['p']:.4f}",
            transform=ax.transAxes, va="top", fontsize=9,
            bbox={"facecolor": "white", "edgecolor": "none", "alpha": .94, "pad": 2})
    numbers.extend([f"Main test: n={test['n']}; saved permutations={test['permutations']}",
                    f"Observed T={test['T']:.12f}; one-sided add-one p={test['p']:.12f}"])
    save(fig, "fig_students.pdf")


def skill_display_name(skill):
    special = {
        "python": "Python", "sql": "SQL", "r": "R", "excel": "Excel",
        "tableau": "Tableau", "aws": "AWS", "spark": "Spark", "java": "Java",
        "scala": "Scala", "sas": "SAS", "power_bi": "Power BI", "nlp": "NLP",
        "nosql": "NoSQL", "devops": "DevOps", "etl_pipelines": "ETL pipelines",
        "big_data": "Big data platforms", "other_cloud": "Cloud (non-AWS)",
        "software_eng": "Software engineering",
    }
    return special.get(skill, skill.replace("_", " ").capitalize())


def plot_curriculum(d, width, numbers):
    table = d["curriculum"]
    skills = list(table.columns[4:])
    assert table.shape == (43, 31) and len(skills) == 27
    assert table.course_code.is_unique
    assert set(table.course_type) == {"required", "elective"}
    assert set(np.unique(table[skills].to_numpy())) <= {0, 1}
    req = table.loc[table.course_type.eq("required")]
    elec = table.loc[table.course_type.eq("elective")]
    table = pd.concat([req, elec], ignore_index=True)
    values = table[skills].to_numpy(copy=True)
    values[len(req):] *= 2
    # pcolormesh emits vector paths, unlike imshow's raster image in a PDF.
    assert set(table.course_code) == set(COURSE_SHORT_NAMES)
    row_labels = [f"{code}  {COURSE_SHORT_NAMES[code]}" for code in table.course_code]
    fig, ax = plt.subplots(figsize=(11.7, 8.3))
    fig.subplots_adjust(left=.30, right=.985, top=.94, bottom=.22)
    colors = ["#FFFFFF", OUR_COLOR, ELECTIVE_COLOR]
    ax.pcolormesh(np.arange(28), np.arange(44), values,
                  cmap=ListedColormap(colors), norm=BoundaryNorm([-.5, .5, 1.5, 2.5], 3),
                  edgecolors="#E8E8E8", linewidth=.25, rasterized=False)
    ax.set(xlim=(0, 27), ylim=(43, 0), xticks=np.arange(27)+.5,
           yticks=np.arange(43)+.5, xticklabels=[skill_display_name(x) for x in skills], yticklabels=row_labels,
           xlabel="Skill group (binary mapping)", ylabel="Course (code + short name)")
    ax.tick_params(axis="x", labelrotation=90, length=0, pad=5)
    ax.tick_params(axis="y", length=0, pad=4)
    ax.axhline(len(req), color="#555555", lw=1.2)
    ax.legend(handles=[Patch(facecolor=colors[1], label="Required (1)"),
                       Patch(facecolor=colors[2], label="Elective (1)"),
                       Patch(facecolor="white", edgecolor="#BDBDBD", label="Unmapped (0)")],
              loc="lower center", bbox_to_anchor=(.48, 1.018), frameon=False,
              ncol=3, columnspacing=.8, handlelength=1.2)
    numbers.extend(["", "fig_curriculum_map.pdf", "Source: data/curriculum/curriculum_map_final.csv",
                    f"43 courses x 27 skill groups; {len(req)} required rows + {len(elec)} elective rows",
                    "Binary entries read verbatim: 0=not mapped; 1=mapped",
                    "Landscape page: 11.70 x 8.30 inches; row labels: course code + short course name",
                    "Required rows: " + ", ".join(req.course_code),
                    "Elective rows: " + ", ".join(elec.course_code),
                    "Skill columns: " + ", ".join(skills)])
    save(fig, "fig_curriculum_map.pdf")


def update_numbers(lines, names):
    path = OUT / "numbers.txt"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    import re
    sections = re.split(r"(?m)(?=^fig_[a-z_]+\.pdf$)", old)
    kept = [part for part in sections if part.splitlines() and part.splitlines()[0] not in names]
    # New output starts at the first figure section; preserve the existing preamble.
    first = next(i for i, line in enumerate(lines) if line in names)
    path.write_text("".join(kept).rstrip()+"\n\n"+"\n".join(lines[first:])+"\n", encoding="utf-8")


def plot_supply_demand(d, width, numbers):
    labels = dict(zip(
        ['mathematics','python','machine_learning','statistics','sql','r','data_visualization','other_cloud','aws','spark','etl_pipelines','big_data'],
        ['Mathematics','Python','Machine learning','Statistics','SQL','R','Data visualization','Cloud (non-AWS)','AWS','Spark','ETL pipelines','Big data platforms']))
    supply = d['supply'].query("scenario == 'required'").set_index('group_id')['count']
    t = pd.DataFrame({'Required courses': supply / supply.sum() * 100})
    for role in ['Data Scientist','Data Engineer']:
        t[role] = d['demand'].query("cohort == 'deduplicated' and job_category == @role").set_index('group_id').demand_share * 100
    t = t.loc[[g for g in t.index if g in labels]].sort_values('Required courses', ascending=False, kind='stable')
    fig, ax = plt.subplots(figsize=(width,3.85))
    fig.subplots_adjust(left=.285,right=.975,bottom=.15,top=.88)
    y = np.arange(len(t))
    for offset,col,color,marker in zip([-.22,0,.22],t.columns,[OUR_COLOR,ROLE_COLORS['Data Scientist'],ROLE_COLORS['Data Engineer']],['o','s','^']):
        ax.scatter(t[col],y+offset,s=22,color=color,marker=marker,label=col,zorder=3,linewidths=0)
    ax.set(yticks=y,yticklabels=[labels[g] for g in t.index],ylim=(len(t)-.55,-.55),xlim=(-.6,28),xticks=[0,5,10,15,20,25],xlabel='Skill-group share (%)')
    style(ax)
    fig.legend(loc='upper center',bbox_to_anchor=(.5,.995),ncol=3,frameon=False,columnspacing=1,handletextpad=.3,handlelength=1)
    fig.savefig(Path(__file__).parent/'fig_supply_demand.pdf',metadata={'Title':'','CreationDate':None,'ModDate':None})
    plt.close(fig)
    numbers.extend(['','fig_supply_demand.pdf','Sources: ot/supply_by_group.csv; ot/demand_by_group.csv; cohort=deduplicated','Required supply=count / sum(all 27 group counts); demand=saved demand_share; percent conversion only.','Skill | required supply (%) | Data Scientist (%) | Data Engineer (%)'])
    numbers.extend(g+' | '+' | '.join(f'{v:.9f}' for v in row) for g,row in t.iterrows())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width-in", type=float, default=6.0,
                        help="Two-column PDF width in inches; set to 0.9 * LaTeX textwidth in inches")
    args = parser.parse_args()
    if args.width_in < 5.8:
        parser.error("Width below 5.8 inches cannot accommodate 9-10 pt labels.")
    before = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in SOURCES.items()}
    d = {k: (json.loads(p.read_text(encoding="utf-8-sig")) if p.suffix == ".json"
             else pd.read_csv(p, encoding="utf-8-sig")) for k, p in SOURCES.items()}
    configure()
    OUT.mkdir(parents=True, exist_ok=True)
    required = d["alignment"].query("cohort == 'deduplicated' and scenario == 'required'")
    order = required.sort_values("ot_distance").job_category.tolist()
    assert set(order) == set(ROLE_COLORS)
    numbers = ["Chapter 5 figure numbers (read from final frozen results)",
               "OT source prefix: outputs/submission/03_fit/; curriculum source as specified below.",
               "No statistical estimates recalculated. Percent-unit conversion and rounding only.",
               "Histograms bin saved draws only; no KDE, resampling or inferential recalculation.",
               f"Two-column PDFs: native width {args.width_in:.2f} inches; curriculum map: landscape; font sizes 9-9.5 pt; no in-figure titles.",
               f"Our profiles={OUR_COLOR}; references={REFERENCE_COLOR}; histograms={HISTOGRAM_COLOR}; elective mappings={ELECTIVE_COLOR}",
               "Role colors: " + "; ".join(f"{r}={c}" for r, c in ROLE_COLORS.items()), ""]
    plot_fit(d, order, args.width_in, numbers)
    plot_students(d, args.width_in, numbers)
    plot_supply_demand(d, args.width_in, numbers)
    after = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in SOURCES.items()}
    assert before == after, "An analytical input changed during plotting."
    update_numbers(numbers, ["fig_fit.pdf", "fig_students.pdf", "fig_supply_demand.pdf"])
    print("Created three revised vector PDFs and updated numbers.txt in", OUT)
    print("All allowlisted input hashes unchanged.")


if __name__ == "__main__":
    main()
