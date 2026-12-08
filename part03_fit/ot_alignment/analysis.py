"""基于共现 PPMI 的课程—岗位平衡 OT；不下载模型、不使用 GPU。"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import ot
import pandas as pd
import scipy.sparse as sp

CATEGORIES = ["Data Analyst", "Data Scientist", "Data Engineer", "ML Engineer", "Data Architect"]
FOUNDATIONS = {"mathematics", "statistics"}
SCENARIOS = {
    "required": "只修必修",
    "required_electives": "必修 + 全部选修",
    "required_no_foundation": "必修（不计数学、统计供给）",
    "required_electives_no_foundation": "必修 + 全部选修（不计数学、统计供给）",
}


@dataclass
class Inputs:
    """已验证行列对应关系的只读输入。"""

    matrix: sp.csr_matrix
    rows: pd.DataFrame
    labels: pd.DataFrame
    jobs: pd.DataFrame
    columns: pd.DataFrame
    groups: pd.DataFrame
    curriculum: pd.DataFrame
    members: list[list[int]]


def load_inputs(root: Path) -> Inputs:
    """读取并严格检查 Part 02 行列映射和人工课程映射。"""
    proc, cur = root / "data/processed", root / "data/curriculum"
    matrix = sp.load_npz(proc / "job_skill_binary_matrix.npz").tocsr()
    rows = pd.read_csv(proc / "job_skill_matrix_rows.csv")
    labels = pd.read_csv(proc / "job_category_labels.csv")
    jobs = pd.read_csv(proc / "cleaned_jobs.csv", usecols=["job_link", "summary_group_id"])
    columns = pd.read_csv(proc / "job_skill_matrix_columns.csv")
    groups = pd.read_csv(cur / "skill_groups.csv")
    curriculum = pd.read_csv(cur / "curriculum_map_final.csv", encoding="utf-8-sig")
    assert matrix.shape == (len(rows), len(columns)), "矩阵与行列映射尺寸不一致"
    assert np.array_equal(rows.row_index, np.arange(len(rows))), "row_index 顺序错误"
    assert np.array_equal(columns.column_index, np.arange(len(columns))), "column_index 顺序错误"
    assert rows.job_link.is_unique and columns.canonical_skill.is_unique
    assert np.array_equal(rows.job_link, labels.job_link), "岗位标签与矩阵行未对齐"
    assert np.array_equal(rows.job_link, jobs.job_link), "岗位描述与矩阵行未对齐"
    assert jobs.summary_group_id.notna().all(), "缺失去重分组"
    assert rows.skills_missing.notna().all()
    assert rows.skills_missing.isin([True, False]).all(), "skills_missing 必须为布尔值"
    assert (matrix.data == 1).all(), "输入必须为二值矩阵"
    assert matrix[rows.skills_missing.to_numpy(dtype=bool)].nnz == 0
    assert groups.group_id.is_unique and groups.group_id.notna().all()
    assert curriculum.course_code.is_unique, "每门课程应只有一条最终映射"
    assert curriculum.course_type.isin(["required", "elective"]).all()
    assert curriculum[groups.group_id].isin([0, 1]).all().all(), "课程映射必须为 0/1"
    assert FOUNDATIONS.issubset(set(groups.group_id))
    index = {skill: i for i, skill in enumerate(columns.canonical_skill)}
    members = [[index[skill] for skill in skills.split("|")] for skills in groups.matrix_skills]
    assert all(m and len(m) == len(set(m)) for m in members)
    return Inputs(matrix, rows, labels, jobs, columns, groups, curriculum, members)


def cohort_masks(data: Inputs) -> dict[str, np.ndarray]:
    """主分析按描述组保留第一行；全量敏感性分析保留重复，均排除缺失技能。"""
    eligible = ~data.rows.skills_missing.to_numpy(dtype=bool)
    return {
        "deduplicated": eligible & ~data.jobs.summary_group_id.duplicated().to_numpy(),
        "full": eligible,
    }


def skill_embeddings(matrix: sp.spmatrix, dim: int = 64) -> np.ndarray:
    """沿用原型的 PPMI + U sqrt(S)；先转 float64，防止 uint8 共现计数溢出。"""
    if not 1 <= dim <= matrix.shape[1]:
        raise ValueError("PPMI 维数须介于 1 与技能列数之间")
    x = matrix.astype(np.float64)
    co = (x.T @ x).toarray()
    np.fill_diagonal(co, 0)
    total, marginal = co.sum(), co.sum(axis=1)
    if total <= 0:
        raise ValueError("没有技能共现，无法估计 PPMI 距离")
    with np.errstate(divide="ignore", invalid="ignore"):
        ppmi = np.maximum(np.log(co * total / np.outer(marginal, marginal)), 0)
    ppmi = np.nan_to_num(ppmi, nan=0, posinf=0, neginf=0)
    u, singular, _ = np.linalg.svd(ppmi, full_matrices=False)
    embedding = u[:, :dim] * np.sqrt(singular[:dim])
    norms = np.linalg.norm(embedding, axis=1, keepdims=True)
    return np.divide(embedding, norms, out=np.zeros_like(embedding), where=norms > 1e-12)


def group_distances(embedding: np.ndarray, members: list[list[int]]) -> np.ndarray:
    """组内等权平均技能向量，再取归一化组向量的余弦代价。"""
    grouped = np.stack([embedding[m].mean(axis=0) for m in members])
    norms = np.linalg.norm(grouped, axis=1, keepdims=True)
    if np.any(norms <= 1e-12):
        raise ValueError("存在零向量技能组，不能为该组定义余弦距离")
    grouped /= norms
    distance = np.clip(1 - grouped @ grouped.T, 0, 2)
    distance = (distance + distance.T) / 2
    np.fill_diagonal(distance, 0)
    return distance


def supply_counts(data: Inputs, scenario: str) -> np.ndarray:
    """每个课程—技能组的 1 算一次供给；基础课版本仅剔除两个技能组的供给。"""
    if scenario not in SCENARIOS:
        raise ValueError(f"未知口径：{scenario}")
    courses = data.curriculum
    if not scenario.startswith("required_electives"):
        courses = courses[courses.course_type == "required"]
    counts = courses[data.groups.group_id].sum().to_numpy(dtype=float)
    if scenario.endswith("no_foundation"):
        counts[data.groups.group_id.isin(FOUNDATIONS)] = 0
    if counts.sum() <= 0:
        raise ValueError("课程供给总量为零")
    return counts


def solve_transport(a: np.ndarray, b: np.ndarray, cost: np.ndarray) -> tuple[np.ndarray, float]:
    """求解精确平衡 OT，并检查供给、需求边际和非负性。"""
    a, b, cost = np.asarray(a, float), np.asarray(b, float), np.asarray(cost, float)
    if cost.shape != (len(a), len(b)) or not all(np.isfinite(v).all() for v in (a, b, cost)):
        raise ValueError("OT 输入尺寸或有限性错误")
    if any((v < 0).any() for v in (a, b, cost)):
        raise ValueError("OT 输入必须非负")
    if not np.isclose(a.sum(), 1, atol=1e-10, rtol=0) or not np.isclose(b.sum(), 1, atol=1e-10, rtol=0):
        raise ValueError("供给与需求须分别归一化为 1")
    plan = ot.emd(a, b, cost, numItermax=100000, check_marginals=True)
    np.testing.assert_allclose(plan.sum(axis=1), a, atol=1e-9, rtol=0)
    np.testing.assert_allclose(plan.sum(axis=0), b, atol=1e-9, rtol=0)
    assert plan.min() >= -1e-12
    return plan, float(np.sum(plan * cost))


def analyze(data: Inputs, dim: int = 64) -> dict:
    """计算四种供给口径、两种样本口径、五类岗位的 OT 及可直接解释的覆盖率。"""
    masks = cohort_masks(data)
    # 所有情景共用去重样本拟合的几何，避免全量敏感性分析混入距离变化。
    cost = group_distances(skill_embeddings(data.matrix[masks["deduplicated"]], dim), data.members)
    group_hits = np.column_stack([
        np.asarray(data.matrix[:, m].astype(np.int64).sum(axis=1)).ravel() > 0
        for m in data.members
    ])
    supplies = {scenario: supply_counts(data, scenario) for scenario in SCENARIOS}
    summary, details, demand_rows, audit, plans = [], [], [], [], {}
    for cohort, mask in masks.items():
        for category in CATEGORIES:
            selected = mask & (data.labels.job_category == category).to_numpy() & (
                data.labels.classification_status == "classified").to_numpy()
            n_jobs = int(selected.sum())
            if not n_jobs:
                raise ValueError(f"{cohort}/{category} 没有 classified 岗位")
            counts = group_hits[selected].sum(axis=0)
            if not counts.sum():
                raise ValueError(f"{cohort}/{category} 在技能组中没有需求")
            rate, b = counts / n_jobs, counts / counts.sum()
            context = {"cohort": cohort, "job_category": category, "n_jobs": n_jobs}
            audit.append({**context, "jobs_with_group": int(group_hits[selected].any(axis=1).sum()),
                          "group_mentions": int(counts.sum())})
            for i, group in data.groups.iterrows():
                demand_rows.append({**context, "group_id": group.group_id, "display_name": group.display_name,
                                    "jobs_mentioning_group": int(counts[i]), "demand_rate": rate[i],
                                    "demand_share": b[i]})
            for scenario, supply in supplies.items():
                a = supply / supply.sum()
                plan, distance = solve_transport(a, b, cost)
                plans[(cohort, scenario, category)] = plan
                incoming_cost = (plan * cost).sum(axis=0)
                deficit, excess = np.maximum(b - a, 0), np.maximum(a - b, 0)
                # 覆盖只判断目录是否映射到该组，以组提及次数加权，不等于岗位达标率。
                coverage = float(b[supply > 0].sum())
                summary.append({**context, "scenario": scenario, "supply_units": float(supply.sum()),
                                "ot_distance": distance, "direct_coverage": coverage,
                                "uncovered_demand": 1 - coverage,
                                "share_deficit_total": float(deficit.sum()),
                                "max_marginal_error": float(max(abs(plan.sum(1) - a).max(), abs(plan.sum(0) - b).max()))})
                ranks = np.empty(len(b), dtype=int)
                ranks[np.argsort(-incoming_cost, kind="stable")] = np.arange(1, len(b) + 1)
                for i, group in data.groups.iterrows():
                    details.append({**context, "scenario": scenario, "group_id": group.group_id,
                                    "display_name": group.display_name, "supply_count": supply[i],
                                    "supply_share": a[i], "demand_rate": rate[i], "demand_share": b[i],
                                    "directly_covered": bool(supply[i] > 0), "share_deficit": deficit[i],
                                    "share_excess": excess[i], "incoming_transport_cost": incoming_cost[i],
                                    "cost_share": incoming_cost[i] / distance if distance > 0 else 0,
                                    "cost_rank": int(ranks[i])})
    return {"cost": cost, "plans": plans, "summary": pd.DataFrame(summary),
            "details": pd.DataFrame(details), "demand": pd.DataFrame(demand_rows),
            "audit": pd.DataFrame(audit), "supplies": supplies,
            "cohort_sizes": {k: int(v.sum()) for k, v in masks.items()}}
