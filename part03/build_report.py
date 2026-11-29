"""Generate a focused report from archived, audited experiment outputs."""

from pathlib import Path
import json, html, hashlib
import numpy as np, pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak,
    KeepTogether,
)
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4

P = Path(__file__).resolve().parent
R = P / "results"
W = A4[0] - 86
story = []
md = []
styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        name="TitleCustom",
        fontName="Helvetica-Bold",
        fontSize=24,
        leading=29,
        textColor=colors.HexColor("#16364d"),
        spaceAfter=15,
    )
)
styles.add(
    ParagraphStyle(
        name="BodyCustom", fontName="Helvetica", fontSize=10, leading=14, spaceAfter=8
    )
)
styles.add(
    ParagraphStyle(name="CellCustom", fontName="Helvetica", fontSize=8, leading=10)
)
styles.add(
    ParagraphStyle(
        name="CaptionCustom",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=colors.HexColor("#4a5965"),
        spaceAfter=8,
    )
)


def text(s):
    story.append(Paragraph(html.escape(s), styles["BodyCustom"]))
    md.append(s + "\n")


def title(s):
    story.append(Paragraph(html.escape(s), styles["TitleCustom"]))
    md.append("# " + s + "\n")


def heading(s):
    story.append(Paragraph(html.escape(s), styles["Heading2"]))
    md.append("## " + s + "\n")


def table(headers, rows, widths=None):
    data = [
        [Paragraph(html.escape(str(v)), styles["CellCustom"]) for v in row]
        for row in [headers] + rows
    ]
    t = Table(
        data,
        colWidths=(
            [W * x for x in widths] if widths else [W / len(headers)] * len(headers)
        ),
        repeatRows=1,
        hAlign="LEFT",
    )
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfeaf0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.HexColor("#708a9a")),
                ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#dce2e6")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([t, Spacer(1, 10)])
    md.extend(
        [
            "| " + " | ".join(map(str, headers)) + " |",
            "| " + " | ".join(["---"] * len(headers)) + " |",
        ]
        + [
            "| " + " | ".join(str(v).replace("|", " / ") for v in row) + " |"
            for row in rows
        ]
        + [""]
    )


def picture(path, width=W, maxheight=290):
    from PIL import Image as PIL

    w, h = PIL.open(path).size
    height = width * h / w
    if height > maxheight:
        width *= maxheight / height
        height = maxheight
    story.append(Image(str(path), width=width, height=height))
    story.append(Spacer(1, 8))
    md.append(f"![{path.stem}]({path.relative_to(P)})\n")


def caption(s):
    story.append(Paragraph(html.escape(s), styles["CaptionCustom"]))
    md.append("*" + s + "*\n")


def page():
    story.append(PageBreak())
    md.append("\n---\n")


def read(path):
    return pd.read_csv(R / path)


def js(path):
    return json.loads((R / path).read_text())


ks = read("clustering/k_summary.csv")
selection = js("clustering/selection.json")
cl = read("clustering/cluster_duplicate_diagnostics.csv")
scores = read("classification/test_metrics.csv")
assoc = js("association/association_summary.json")
net = js("network/network_summary.json")
sup = js("classification/classification_summary.json")
audit = js("audit/acceptance_summary.json")
rules = read("audit/selected_rule_cases.csv")
out = read("audit/outlier_case_review.csv")
timings = read("association/algorithm_timings.csv")
# A concise rule contrast chart, keeping the complete rule archive out of the main narrative.
show = rules.iloc[:5]
x = np.arange(len(show))
plt.figure(figsize=(8, 3.5))
plt.barh(
    x - 0.17, show.confidence, 0.32, label="Within title category", color="#234c72"
)
plt.barh(
    x + 0.17,
    show.outside_confidence,
    0.32,
    label="Outside title category",
    color="#a8bac8",
)
plt.yticks(
    x, [f"{q.antecedents} -> {q.consequents}" for q in show.itertuples()], fontsize=9
)
plt.xlim(0, 1.05)
plt.xlabel("Confidence")
plt.legend(loc="lower right", fontsize=8)
plt.gca().invert_yaxis()
plt.tight_layout()
plt.savefig(R / "association/rule_contrasts.png", dpi=180, bbox_inches="tight")
plt.close()

title("STAT4073 | Part 03")
text("Data Mining of Job Skills - executed course baselines and evidence review")
text(
    "Repository: Mushroom1017/dm-project | source commit dceed40c2340366a561b3671fd844110c71972b2 | 24 November 2026"
)
heading("What the experiments establish")
text(
    "Skills contain useful structure for describing and predicting title-derived job categories, but the structure is weakly separated and partly driven by repeated recruitment templates. The main contribution is connecting cluster interpretation, conditional association rules and duplicate-aware evaluation, rather than presenting the largest metric as the strongest conclusion."
)
table(
    ["Question", "Executed result", "Interpretation"],
    [
        [
            "RQ1: job clusters",
            "k=8: mean cosine silhouette 0.0319; seed ARI 0.5975",
            "Highest silhouette in k=4-8, but weak separation. One 132-job cluster has only one unique summary.",
        ],
        [
            "RQ2: skill bundles",
            "1,382 bounded overall itemsets; 1,257 overall rules",
            "Apriori and FP-Growth agree. Some extreme subgroup rules are single-template artifacts.",
        ],
        [
            "RQ3: skill network",
            "719 nodes; 133,890 weighted edges; PageRank-frequency rho=0.9348",
            "Popularity rankings add limited information. JSON/XML connect multiple skill groups.",
        ],
        [
            "RQ4: five title categories",
            "Held-out macro-F1: DT .5026; NB .6457; KNN .6379",
            "KNN selected by training CV; NB slightly higher on test. No statistical superiority claim.",
        ],
        [
            "Quality: LOF",
            "12,069 scores; 148 zero vectors remain unscored",
            "Top anomalies often contain relevant engineering skills. Do not automatically delete them.",
        ],
    ],
    [0.18, 0.36, 0.46],
)
heading("Delivery boundary")
text(
    "This report completes Part03.1-03.5 technical baselines and their case review. Part04 embeddings, advanced classifiers, SOTA/LLM methods and curriculum coverage are not included. Part03 completion alone does not satisfy the whole-project advanced-method requirement."
)
text(
    f"Technical acceptance: {audit['passed']:,} recorded checks passed, {audit['failed']} failed; {audit['protected_input_files']} local source files remained byte-identical. Team peer review and final semantic acceptance are still human responsibilities."
)
page()

title("01 | Input and evaluation policy")
text(
    "The verified binary representation contains 12,217 jobs, 719 selected terms and 165,396 nonzero entries. Of these jobs, 12,069 have nonzero vectors. The remaining 148 consist of 5 missing skill sources and 143 observed lists with no selected terms. Every output retains job_link and row_index mapping."
)
heading("TF-IDF provenance and preservation")
text(
    "The original TF-IDF NPZ could not be downloaded through the GitHub connector because the large binary read returned no content. Its bytes were not verified. A new Part03 copy was reconstructed from the downloaded binary matrix and saved IDF, with idf(s)=log((1+12,217)/(1+df(s)))+1 followed by row L2 normalization. Raw skill transactions independently reproduce every selected binary entry, and saved IDF matches the formula to numerical tolerance. No Part02 artifact was overwritten."
)
table(
    ["Module", "Population / denominator", "Evaluation safeguards"],
    [
        [
            "Clustering / LOF",
            "12,069 nonzero jobs",
            "148 excluded rows remain explicitly mapped. No learned title labels enter fitting.",
        ],
        [
            "Association",
            "12,212 observed skill sources",
            "143 empty selected baskets remain in support denominator; 5 missing sources excluded.",
        ],
        [
            "Network",
            "719 selected terms; positive co-occurrence edges",
            "Counts use int64; diagonals removed; complete graph used for scoring.",
        ],
        [
            "Classification",
            "5,582 single-match title categories",
            "Ambiguous/unclassified titles excluded; training-only vocabulary and IDF; connected duplicate groups never cross folds.",
        ],
    ],
    [0.22, 0.34, 0.44],
)
heading("Inherited uncertainty remains visible")
text(
    "The Part02 audit flagged 35 selected terms for review, including 12 definite non-skill types. This run keeps the technical baseline unchanged. Terms such as degree requirements and location remnants must not be interpreted as validated skills. Three previously approved aliases are reused; unresolved equivalents such as aws / amazon web services remain separate."
)
text(
    "Five title categories are heuristic proxies. The 6,596 unclassified and 39 ambiguous jobs remain in unsupervised analyses, rather than being silently assigned a class. Raw summaries are used only for grouping and review, never as classification predictors."
)
text(
    "Sampling is a short 2024 LinkedIn snapshot, not a random labor-market sample. Posting counts can contain repeated templates; they are not independent employer counts. No trend, salary, causal effect or curriculum coverage estimate is inferred."
)
page()

title("02 | Clustering: quality versus stability")
text(
    "Ordinary K-means was fit on normalized TF-IDF for k=4-8, with five fixed seeds and 10 initializations per seed. Its objective is Euclidean SSE, not cosine or spherical K-means. Cosine silhouette uses the same saved 2,000-job random sample for all 25 runs; DB uses all 12,069 jobs with Euclidean distance. Seed SD is not a confidence interval for the population."
)
table(
    [
        "k",
        "Mean silhouette",
        "Seed SD",
        "Mean DB",
        "Mean stability ARI",
        "Mean title NMI",
    ],
    [
        [
            int(q.k),
            f"{q.silhouette_mean:.4f}",
            f"{q.silhouette_sd:.4f}",
            f"{q.db_mean:.3f}",
            f"{q.stability_ari_mean:.4f}",
            f"{q.title_nmi_mean:.4f}",
        ]
        for q in ks.itertuples()
    ],
    [0.06, 0.20, 0.15, 0.15, 0.24, 0.20],
)
picture(R / "clustering/cluster_selection.png", maxheight=210)
text(
    "Selection was fixed before interpreting titles: maximize mean cosine silhouette within k=4-8, then choose the lowest-SSE seed for that k. The selected run is k=8, seed=17. k=5 is a useful stability reference (ARI 0.9613), but is not substituted after seeing the result. No globally optimal k is claimed: k=8 is the boundary of the requested search range."
)
comp = read("clustering/algorithm_comparison_same_sample.csv")
table(
    ["Same 2,000-job fit", "Cosine silhouette", "DB", "Smallest / largest cluster"],
    [
        [
            q.method.replace("_", " "),
            f"{q.cosine_silhouette:.4f}",
            f"{q.davies_bouldin_euclidean:.3f}",
            f"{q.smallest_cluster} / {q.largest_cluster}",
        ]
        for q in comp.itertuples()
    ],
    [0.42, 0.19, 0.13, 0.26],
)
text(
    "Average-linkage cosine hierarchical clustering is a resource-bounded comparator, not a full-data alternative. Both algorithms above were fit and evaluated on exactly the same sample. Hierarchical clustering has a lower DB but produces a 1,747-job dominant group; the metrics disagree, so none is a universal quality verdict."
)
page()

title("03 | Interpreting the job clusters")
profiles = read("clustering/cluster_top_skills.csv")
table(
    [
        "Cluster / jobs",
        "Provisional interpretation",
        "Leading weighted terms",
        "Unique summaries",
    ],
    [
        [
            f"C{q.cluster} / {q.jobs:,}",
            q.provisional_name,
            ", ".join(
                profiles[
                    (profiles.cluster == q.cluster) & (profiles["rank"] <= 3)
                ].skill
            ),
            q.unique_summaries,
        ]
        for q in cl.itertuples()
    ],
    [0.14, 0.34, 0.36, 0.16],
)
picture(R / "clustering/cluster_skill_profiles.png", maxheight=220)
text(
    "C2 is the clearest caution: all 132 jobs share one exact summary. Its probabilistic-graphs / reinforcement-learning profile describes a repeated MLOps template, not an established occupational class. C0 also has 245/332 rows with repeated summaries. C7 is a heterogeneous residual group; it should not receive an overly specific job label."
)
text(
    "C1, C3, C4 and C6 give interpretable analytics, engineering, governance and ML themes. Cluster names are analyst descriptions supported by term profiles and representative titles. They are not labels used to fit K-means. The title comparison uses only 5,552 nonzero jobs with a single title-rule label; full cross-tabs and separate status counts are saved."
)
caption(
    "Lecture10 ordered-similarity validation is also saved as clustering/sorted_similarity.png. The full profiles, 40 representative jobs, 25 assignment columns and all centroids are retained for review."
)
page()

title("04 | Association: useful and misleading rules")
text(
    "Apriori and FP-Growth use the same 12,212 observed baskets, 719-term vocabulary, minimum support .02 and maximum itemset length 3. Both recover 1,382 itemsets with identical supports. Rules require confidence >=.60 and lift >=1.20. Subgroup support is max(.02, 20/n), preventing rules supported by fewer than 20 postings. Bounded itemsets are intentional; this is not exhaustive mining of arbitrary-length rules."
)
med = timings.groupby("algorithm").seconds.median()
text(
    f"Three local timing repeats give median Apriori {med['Apriori']:.3f}s versus FP-Growth {med['FP-Growth']:.3f}s. Apriori is faster here; FP-Growth is not assumed always superior. Timing covers itemset mining, not rule interpretation, and is specific to this sparse dataset and implementation."
)
table(
    [
        "Title group / rule",
        "Support",
        "Conf.",
        "Lift",
        "Unique summaries / joint postings",
    ],
    [
        [
            f"{q.group}: {q.antecedents} -> {q.consequents}",
            f"{q.support:.3f}",
            f"{q.confidence:.3f}",
            f"{q.lift:.2f}",
            f"{q.joint_unique_summaries} / {q.joint_count}",
        ]
        for q in rules.iloc[:5].itertuples()
    ],
    [0.47, 0.10, 0.10, 0.10, 0.23],
)
picture(R / "association/rule_contrasts.png", maxheight=205)
text(
    "Within Data Analysts, Tableau -> data visualization has confidence .739 versus .494 outside; Data Architects show data governance -> data modeling at .628 versus .341 outside. Conversely, Docker -> Kubernetes has high within-engineer lift but lower confidence than outside the category (.743 versus .814); it is a shared technical stack, not a distinctive engineer-only rule."
)
text(
    "The most dramatic gaps are unreliable as broad demand claims: helm -> airflow has 47 supporting Data Engineer postings but only one summary; hiring -> probabilistic graphs has 75 ML Engineer postings but only one summary. The same template effects appear in clustering. All 70,723 subgroup rules are archived; the report uses a small, explicitly illustrative subset. No multiple-testing significance or causal interpretation is claimed."
)
page()

title("05 | Link analysis: beyond popularity")
text(
    f"The complete weighted graph has {net['nodes']} skills and {net['edges']:,} edges. PageRank uses damping .85; HITS uses normalized power iteration. PageRank-frequency Spearman correlation is {net['pagerank_frequency_spearman']:.4f}; 11 of the top 12 skills overlap. HITS-frequency correlation is {net['hits_frequency_spearman']:.4f}. Ranking similarity is a result, not a failure to hide."
)
picture(R / "network/skill_network.png", maxheight=360)
text(
    "The graph is undirected/symmetric. HITS hubs and authorities therefore coincide numerically (maximum difference below 4e-16); this does not establish two distinct job-market roles. PageRank is also extremely close to weighted degree (rho .9875)."
)
text(
    "Bridge analysis uses weighted Louvain, a supplementary method explicitly listed in the outline, with resolution=1 and seed=4073. It yields six groups (sizes 334, 211, 98, 34, 22, 20) and modularity .2007. This is not the pilot outline's four-community result. The main themes are mixed analytics/operations, ML/engineering, and data governance; the smaller groups remain mixed. Community stability was not tested, so the partition is exploratory."
)
caption(
    "An initial course-only four-group hierarchical diagnostic left 687/719 skills in one group, making bridge interpretation unhelpful. It is retained as a diagnostic archive; the final figures and scores use Louvain. All scores use the complete graph, even though the picture shows only 30 nodes and stronger edges."
)
page()

title("06 | Bridge evidence and its limits")
text(
    "A bridge score describes how a skill distributes co-occurrence strength across groups: P(s)=1-sum_g(w_sg / w_s)^2. It is an application measure, not causal importance. Rankings for all skills are saved; the case shortlist requires frequency >=100 so that very small occurrence counts do not dominate the narrative."
)
bridges = read("network/bridge_cases.csv")
table(
    ["Skill", "Job frequency", "Participation", "PageRank rank"],
    [
        [q.skill, q.frequency, f"{q.bridge_participation:.3f}", q.pagerank_rank]
        for q in bridges.head(8).itertuples()
    ],
    [0.43, 0.19, 0.20, 0.18],
)
evidence = read("network/bridge_group_evidence.csv")
table(
    ["JSON connects to group", "Strength share", "Strongest observed neighbors"],
    [
        [q.group, f"{q.strength_share:.1%}", q.strongest_neighbors]
        for q in evidence[evidence.skill.eq("json")].itertuples()
    ],
    [0.24, 0.19, 0.57],
)
text(
    "JSON appears in 155 jobs and XML in 156. JSON distributes substantial strength across the mixed analytics group (27.1%), ML/engineering (24.4%), governance (12.6%) and a format/semantic-tool group (33.7%). Its observed links to SQL, Python, data modeling, XML and SPARQL support a concrete data-exchange interpretation. XML shows a similar spread. This is more informative than simply repeating Python's popularity rank, but it remains a co-occurrence description."
)
text(
    "The community partition, corpus duplicates, long skill lists and unresolved aliases all affect the bridge ranking. For example, aws and amazon web services remain separate baseline nodes; they should not be presented as unrelated technologies. No course-coverage or hiring-success claim follows from these scores."
)
page()

title("07 | Classification without duplicate leakage")
text(
    "Five single-match title categories give 5,582 eligible jobs: 4,466 train and 1,116 test. The first fold of fixed-seed five-fold StratifiedGroupKFold approximates an 80/20 split. Connected components combine exact UTF-8 summary hashes and numeric LinkedIn IDs before any split. All three models use identical train/test jobs and identical three-fold inner grouped CV."
)
text(
    "Every inner training fold fits its own >=50-job vocabulary and IDF. The final training vocabulary has 293 terms; 30 training and 5 test jobs become zero vectors and remain included with that limitation disclosed. The title text, raw summary and identifiers are never model inputs. Multinomial NB applies the lecture conditional-independence principle to nonnegative TF-IDF weights; this text-style likelihood is a supplementary modeling choice, not the lecture Gaussian example. The tree uses Gini splitting. The small grid contains three configurations per model: tree depth 10/20/unlimited (leaf minimum 5), NB alpha .1/1/10, KNN k=5/15/31 (cosine, distance weights)."
)
table(
    ["Model", "CV macro-F1", "Test accuracy", "Test macro-F1", "Balanced accuracy"],
    [
        [
            q.model,
            f"{q.cv_macro_f1:.4f}",
            f"{q.accuracy:.4f}",
            f"{q.macro_f1:.4f}",
            f"{q.balanced_accuracy:.4f}",
        ]
        for q in scores.itertuples()
    ],
    [0.28, 0.18, 0.18, 0.18, 0.18],
)
picture(R / "classification/KNN_confusion.png", maxheight=260)
text(
    "KNN is selected by CV (.6943); its held-out macro-F1 is .6379. NB has the highest observed test macro-F1 (.6457), but the test set is not used to switch the selected model. The training-majority reference has macro-F1 .1008. With one grouped holdout and no uncertainty interval, the small NB-KNN gap does not establish general superiority."
)
text(
    "KNN confuses 102 of 164 ML Engineer test jobs with Data Scientist. A single duplicate component contributes 136 ML Engineer test jobs, so that class is heavily template-concentrated. This honest held-out-template challenge explains why an apparently strong CV score can degrade on test. Full NB/tree matrices and per-class precision/recall/F1 are saved."
)
page()

title("08 | Error and outlier case review")
table(
    ["Classification case", "Evidence-based interpretation"],
    [
        [
            "Row 14: MLOps -> Scientist",
            "A held-out MLOps template with specialist terms poorly represented in training; an unseen-template generalization problem.",
        ],
        [
            "Row 161: Analyst -> Scientist",
            "Python/R/statistics and engineering tools overlap with scientist features despite the analyst title.",
        ],
        [
            "Row 200: Scientist -> Analyst",
            "SQL/Tableau/Power BI and business-analysis tasks overlap with analyst profiles.",
        ],
        [
            "Row 209: Engineer -> Architect",
            "Data modelling and database design overlap with architectural work.",
        ],
    ],
    [0.34, 0.66],
)
text(
    "These are AI-assisted interpretations of saved title, skill and summary evidence. They do not validate or replace the original heuristic label. The 136-job held-out group is retained in the test set; it was not moved after observing errors."
)
heading("LOF as a quality investigation")
lof = js("outliers/lof_summary.json")
text(
    f"Cosine LOF with 20 neighbors scored 12,069 nonzero jobs. Median score is {lof['score_quantiles']['0.5']:.3f}, the 99th percentile {lof['score_quantiles']['0.99']:.3f}, and maximum {lof['score_quantiles']['1']:.3f}. The 148 zero vectors remain unscored and mapped. No accuracy, probability of error or automatic deletion threshold is reported."
)
table(
    ["Row / score", "Case conclusion"],
    [
        [f"{q.row_index} / {q.lof_score:.3f}", q.review_conclusion]
        for q in out.itertuples()
    ],
    [0.18, 0.82],
)
text(
    "The highest-scored record is a plausible Senior Data Engineer, not an obvious unrelated posting. Its summary appears 53 times while extracted skill lists differ, suggesting extraction consistency deserves review. This limits LOF as a simple non-data-job detector. There are 387 rows in repeated selected-vector groups; tied distances can affect neighborhood scores."
)
text(
    "Implementation boundary: Lecture11 defines a tie-inclusive k-distance neighborhood; sklearn uses a fixed neighbor count. This run is therefore a practical LOF implementation rather than a byte-for-byte realization of every lecture convention. The difference is disclosed and no exact lecture-equivalence claim is made."
)
page()

title("09 | Acceptance, course alignment and use")
table(
    ["Stage", "Acceptance evidence"],
    [
        [
            "Input",
            "Raw historical hashes match; all selected binary entries reconstructed; IDF formula and row norms checked.",
        ],
        [
            "Clustering",
            "25 runs and 50 seed-pair ARIs saved; assignment coverage and title metrics recounted; fair sampled comparator.",
        ],
        [
            "Association",
            "Both algorithms agree on itemsets/support; direct rule recounts and outside-group confidence checks pass.",
        ],
        [
            "Network",
            "int64 co-occurrence counts; symmetric graph; PageRank stationary equation and HITS eigenvector residual checked.",
        ],
        [
            "Classification",
            "No duplicate-component leakage; training vocabulary/IDF recounted; all metrics and confusion cells recomputed.",
        ],
        [
            "LOF / preservation",
            "Finite scores, correct exclusion mapping, source-file hashes unchanged.",
        ],
    ],
    [0.21, 0.79],
)
alignment = [
    [
        "L1-L2",
        "Data objects, quality, integration and transformation; missingness and fixed baseline.",
    ],
    [
        "L3",
        "Transactions, Apriori and FP-Growth; rule confidence. Lift is an outline-specified addition.",
    ],
    [
        "L4-L6",
        "Tree / NB / KNN; holdout, stratified CV and evaluation. Group constraints and macro-F1 are application additions.",
    ],
    [
        "L7-L8",
        "Neural networks / SVM reviewed for scope; not added to the required three-model baseline.",
    ],
    [
        "L9-L10",
        "Cosine similarity, K-means, multiple starts, hierarchical comparator and ordered-similarity validation. Silhouette/DB/NMI/ARI supplement the lectures.",
    ],
    [
        "L11",
        "Density outliers / LOF and case interpretation; practical tie-handling limitation disclosed.",
    ],
    [
        "L12",
        "PageRank and power iteration. Hubs-authorities is mentioned on p49; HITS implementation needs supplementary explanation. Louvain is an outline-listed extension, not lecture content.",
    ],
]
table(["Lecture", "How used"], alignment, [0.15, 0.85])
text(
    "Useful page anchors: L3 p18-30 and p30-58 (Apriori / FP-Growth); L4 p14-20 (evaluation); L6 p11 (tuning k); L9 p7 and p20 (cosine / multiple starts); L10 p44-45 (validity / similarity matrix); L11 p13-15 (LOF); L12 p23, p34-41, p48-49 (power iteration / PageRank / hubs-authorities). Page numbering follows the supplied PDFs."
)
text(
    "Reproduction: install part03/requirements.txt in Python 3.12, then run python part03/run_all.py --output-root part03/results. The script refuses to overwrite completed results. Use the existing Part 02 inputs from the repository. See README for detailed commands."
)
caption(
    "Primary implementation references: scikit-learn 1.8 clustering, StratifiedGroupKFold and LocalOutlierFactor documentation; mlxtend frequent_patterns / association_rules documentation; NetworkX weighted PageRank and louvain_communities documentation. URLs are recorded in references/SOURCES.md. AI assisted the implementation and verification. The outline's peer review by another team member has not been performed by this assistant."
)


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#cbd6dd"))
    canvas.line(43, 37, A4[0] - 43, 37)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#5b6d78"))
    canvas.drawString(
        43, 25, "STAT4073 | Part 03 | technical baseline with disclosed limitations"
    )
    canvas.drawRightString(A4[0] - 43, 25, str(doc.page))
    canvas.restoreState()


SimpleDocTemplate(
    str(P / "PART03_REPORT.pdf"),
    pagesize=A4,
    rightMargin=43,
    leftMargin=43,
    topMargin=38,
    bottomMargin=48,
    title="STAT4073 Part03 - Executed Baselines and Evidence Review",
    author="STAT4073 project group; AI-assisted draft",
).build(story, onFirstPage=footer, onLaterPages=footer)
(P / "PART03_REPORT.md").write_text("\n".join(md), encoding="utf8")
pd.DataFrame(alignment, columns=["lecture", "application"]).to_csv(
    P / "course_alignment.csv", index=False
)
print("Created PDF and Markdown report")
