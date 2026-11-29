"""Render the archived network with a stable group-color legend; no refitting."""

from pathlib import Path
import pandas as pd
import networkx as nx
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

P = Path(__file__).resolve().parent
R = P / "results/network"
c = pd.read_csv(P.parent / "data/processed/job_skill_matrix_columns.csv")
t = (
    pd.read_csv(R / "skill_network_scores.csv")
    .set_index("skill")
    .loc[c.canonical_skill]
    .reset_index()
)
e = pd.read_csv(R / "skill_network_edges.csv")
lookup = {s: i for i, s in enumerate(c.canonical_skill)}
G = nx.Graph()
G.add_nodes_from(range(len(c)))
G.add_weighted_edges_from(
    (lookup[r.skill_a], lookup[r.skill_b], r.cooccurrence) for r in e.itertuples()
)
H = G.subgraph(t.nlargest(30, "pagerank").index).copy()
pos = nx.circular_layout(sorted(H, key=lambda i: (t.loc[i, "skill_group"], i)))
plt.figure(figsize=(12, 8))
nx.draw_networkx_nodes(
    H,
    pos,
    node_size=[120 + t.loc[i, "frequency"] / 10 for i in H],
    node_color=[plt.get_cmap("tab10")(int(t.loc[i, "skill_group"])) for i in H],
    alpha=0.85,
)
visible = [(u, v) for u, v, d in H.edges(data=True) if d["weight"] >= 200]
nx.draw_networkx_edges(
    H,
    pos,
    edgelist=visible,
    alpha=0.18,
    width=[H[u][v]["weight"] / 700 for u, v in visible],
)
for i, (xx, yy) in pos.items():
    plt.text(
        xx * 1.10,
        yy * 1.10,
        c.canonical_skill[i],
        fontsize=9,
        ha="left" if xx > 0.1 else ("right" if xx < -0.1 else "center"),
        va="center",
    )
plt.xlim(-1.65, 1.65)
plt.ylim(-1.25, 1.25)
plt.legend(
    handles=[
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="",
            color=plt.get_cmap("tab10")(int(g)),
            label=f"Group {g}",
        )
        for g in sorted(set(t.loc[list(H), "skill_group"]))
    ],
    loc="upper left",
    frameon=False,
)
plt.axis("off")
plt.title(
    "Top 30 PageRank skills; displayed edges co-occur in >=200 jobs\nScores use the complete graph; colors show Louvain groups"
)
plt.tight_layout()
plt.savefig(R / "skill_network.png", dpi=180, bbox_inches="tight")
plt.close()
