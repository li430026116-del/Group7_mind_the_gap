"""
最优传输（OT）衡量课程投入与岗位需求的对齐程度：原型。

这是一个探索性原型，供后续完整实现参考，不是最终结果。
- 供给：每个技能组被多少门必修课覆盖（data/curriculum/curriculum_map_final.csv）
- 需求：每类岗位中，至少提到该技能组一个技能的岗位占比
- 距离：技能组之间的余弦距离，技能向量由岗位技能共现的 PPMI 矩阵做 SVD 得到（不需要下载模型）
- 平衡 OT（POT 库的 ot.emd），按 summary_group_id 去重

运行（仓库根目录）：
    .\\.venv\\Scripts\\python.exe -m pip install pot
    .\\.venv\\Scripts\\python.exe -m part04_bonus.ot_alignment.prototype
"""
import argparse
from pathlib import Path

import numpy as np
import ot
import pandas as pd
import scipy.sparse as sp

CATS = ["Data Analyst", "Data Scientist", "Data Engineer", "ML Engineer", "Data Architect"]


def skill_embeddings(X, dim=64):
    """由岗位 × 技能二值矩阵计算 PPMI 共现矩阵，再用 SVD 得到技能向量（L2 归一化）。"""
    co = (X.T @ X).toarray().astype(float)
    np.fill_diagonal(co, 0)
    total, p = co.sum(), co.sum(1)
    with np.errstate(divide="ignore", invalid="ignore"):
        pmi = np.log(co * total / np.outer(p, p))
    ppmi = np.nan_to_num(np.maximum(pmi, 0), posinf=0)
    u, s, _ = np.linalg.svd(ppmi, full_matrices=False)
    e = u[:, :dim] * np.sqrt(s[:dim])
    return e / (np.linalg.norm(e, axis=1, keepdims=True) + 1e-12)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".", help="仓库根目录")
    args = ap.parse_args()
    root = Path(args.root)
    proc, cur = root / "data/processed", root / "data/curriculum"

    X = sp.load_npz(proc / "job_skill_binary_matrix.npz").tocsr()
    cols = pd.read_csv(proc / "job_skill_matrix_columns.csv")
    rows = pd.read_csv(proc / "job_skill_matrix_rows.csv")
    lab = pd.read_csv(proc / "job_category_labels.csv")
    jobs = pd.read_csv(proc / "cleaned_jobs.csv", usecols=["job_link", "summary_group_id"])
    assert (rows.job_link.values == lab.job_link.values).all()
    assert (rows.job_link.values == jobs.job_link.values).all()

    # 去重：每个 summary_group_id 保留第一条；排除技能缺失行
    keep = (~jobs.summary_group_id.duplicated()).values & (~rows.skills_missing.astype(bool)).values
    X, lab = X[keep], lab[keep].reset_index(drop=True)

    E = skill_embeddings(X)
    idx = {s: i for i, s in enumerate(cols.canonical_skill)}
    groups = pd.read_csv(cur / "skill_groups.csv")
    members = [[idx[s] for s in ms.split("|")] for ms in groups.matrix_skills]
    gE = np.stack([E[m].mean(0) for m in members])
    gE /= np.linalg.norm(gE, axis=1, keepdims=True)
    M = np.clip(1 - gE @ gE.T, 0, None)          # 技能组之间的余弦距离

    cmap = pd.read_csv(cur / "curriculum_map_final.csv", encoding="utf-8-sig")
    req = cmap[cmap.course_type == "required"]
    supply = np.array([req[g].sum() for g in groups.group_id], float)
    a = supply / supply.sum()

    Xc = X.tocsc()
    out = []
    for cat in CATS:
        sel = (lab.job_category == cat).values & (lab.classification_status == "classified").values
        demand = np.array([(np.asarray(Xc[sel][:, m].sum(1)).ravel() > 0).mean() for m in members])
        b = demand / demand.sum()
        P = ot.emd(a, b, M)
        W = float((P * M).sum())
        gap = (P * M).sum(0)
        out.append({
            "job_category": cat, "n_jobs": int(sel.sum()), "ot_distance": round(W, 3),
            "top_gaps": ", ".join(groups.group_id[np.argsort(-gap)[:4]]),
            "over_emphasised": ", ".join(groups.group_id[np.argsort(-(a - b))[:3]]),
        })
    print(pd.DataFrame(out).to_string(index=False))


if __name__ == "__main__":
    main()
