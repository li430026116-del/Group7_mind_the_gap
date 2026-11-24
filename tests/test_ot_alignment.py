"""真实数据小子集上的离线回归、求解与导出契约测试。"""

from dataclasses import replace
from pathlib import Path
import socket

import numpy as np
import pandas as pd
import pytest
from scipy.optimize import linprog
import scipy.sparse as sp

from part04_bonus.ot_alignment.analysis import (
    CATEGORIES, FOUNDATIONS, analyze, cohort_masks, group_distances,
    load_inputs, skill_embeddings, solve_transport, supply_counts,
)
from part04_bonus.ot_alignment.run import export_results

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    """任何意外网络请求均直接失败。"""
    def deny(*args, **kwargs):
        raise AssertionError("OT 测试必须离线")
    monkeypatch.setattr(socket.socket, "connect", deny)
    monkeypatch.setattr(socket, "create_connection", deny)


@pytest.fixture(scope="module")
def data():
    """读取真实接口；计算只取小子集。"""
    return load_inputs(ROOT)


@pytest.fixture(scope="module")
def small(data):
    """真实岗位中抽取每类前 60 行，补少量组成员实例以覆盖所有技能组。"""
    chosen = set()
    for category in CATEGORIES:
        chosen.update(np.flatnonzero((data.labels.job_category == category)
                                    & (data.labels.classification_status == "classified"))[:60])
    for members in data.members:
        for member in members:
            chosen.update(data.matrix[:, member].nonzero()[0][:3])
    indices = np.array(sorted(chosen))
    return replace(data, matrix=data.matrix[indices], rows=data.rows.iloc[indices].reset_index(drop=True),
                   labels=data.labels.iloc[indices].reset_index(drop=True),
                   jobs=data.jobs.iloc[indices].reset_index(drop=True))


@pytest.fixture(scope="module")
def result(small):
    """一个共享的 CPU 小样本分析，避免重复 SVD。"""
    return analyze(small, dim=16)


def test_input_order_rejected(monkeypatch):
    """标签错位必须在任何计算前停止，不能静默产生错误岗位需求。"""
    original = pd.read_csv
    def shuffled(path, *args, **kwargs):
        frame = original(path, *args, **kwargs)
        if Path(path).name == "job_category_labels.csv":
            frame = frame.iloc[::-1].reset_index(drop=True)
        return frame
    monkeypatch.setattr(pd, "read_csv", shuffled)
    with pytest.raises(AssertionError, match="岗位标签"):
        load_inputs(ROOT)


def test_cohorts_exclude_missing_and_keep_first(data):
    """按实际重复描述与缺失行检查纳入规则。"""
    masks = cohort_masks(data)
    assert data.rows.loc[masks["full"], "skills_missing"].eq(False).all()
    assert data.jobs.loc[masks["deduplicated"], "summary_group_id"].is_unique
    assert not (masks["deduplicated"] & ~masks["full"]).any()
    for positions in data.jobs.groupby("summary_group_id").indices.values():
        if len(positions) > 1:
            assert not masks["deduplicated"][positions[1:]].any()
    assert masks["full"].sum() > masks["deduplicated"].sum()


def test_uint8_cooccurrence_overflow_regression(data):
    """用真实 Python+SQL 岗位触发超过 255 的共现，结果须与 float64 相同。"""
    index = data.columns.set_index("canonical_skill").column_index
    pairs = np.asarray(data.matrix[:, [index.python, index.sql]].sum(1)).ravel() == 2
    chosen = np.flatnonzero(pairs)[:400]
    x = data.matrix[chosen, :24]
    co = (x.astype(float).T @ x.astype(float)).toarray()
    np.fill_diagonal(co, 0)
    assert co.max() > 255
    assert not np.array_equal((x.T @ x).toarray(), (x.astype(float).T @ x.astype(float)).toarray())
    a, b = skill_embeddings(x, 12), skill_embeddings(x.astype(float), 12)
    np.testing.assert_allclose(a @ a.T, b @ b.T, atol=1e-12)


def test_foundation_supply_retains_other_course_skills(data):
    """基础口径只清零数学、统计供给，统计课带来的 R 供给仍保留。"""
    foundations = data.groups.group_id.isin(FOUNDATIONS).to_numpy()
    for base in ["required", "required_electives"]:
        regular = supply_counts(data, base)
        adjusted = supply_counts(data, base + "_no_foundation")
        np.testing.assert_array_equal(adjusted[~foundations], regular[~foundations])
        assert (adjusted[foundations] == 0).all()
        assert adjusted[data.groups.group_id.eq("r")].sum() > 0
    assert (supply_counts(data, "required_electives") >= supply_counts(data, "required")).all()


def test_demand_denominators_and_classification(small, result):
    """独立重算小样本每类每组的命中计数及两种分母。"""
    mask = cohort_masks(small)["deduplicated"]
    for category in CATEGORIES:
        select = mask & small.labels.job_category.eq(category) & small.labels.classification_status.eq("classified")
        counts = np.array([(small.matrix[select.to_numpy()][:, m].sum(1).A.ravel() > 0).sum() for m in small.members])
        actual = result["demand"].query("cohort == 'deduplicated' and job_category == @category")
        np.testing.assert_array_equal(actual.jobs_mentioning_group, counts)
        np.testing.assert_allclose(actual.demand_rate, counts / select.sum())
        np.testing.assert_allclose(actual.demand_share, counts / counts.sum())


def test_transport_marginals_and_cost_accounting(result):
    """所有情景保留 27 个节点，行列和、缺口代价之和及排名均可重建。"""
    assert len(result["plans"]) == 40
    cost = result["cost"]
    np.testing.assert_allclose(cost, cost.T, atol=1e-12)
    np.testing.assert_array_equal(cost.diagonal(), 0)
    assert np.isfinite(cost).all() and (cost >= 0).all()
    for (cohort, scenario, category), plan in result["plans"].items():
        detail = result["details"].query("cohort == @cohort and scenario == @scenario and job_category == @category")
        summary = result["summary"].query("cohort == @cohort and scenario == @scenario and job_category == @category").iloc[0]
        np.testing.assert_allclose(plan.sum(1), detail.supply_share, atol=1e-9)
        np.testing.assert_allclose(plan.sum(0), detail.demand_share, atol=1e-9)
        assert plan.shape == (27, 27) and plan.min() >= 0
        assert np.isclose((plan * cost).sum(), summary.ot_distance)
        assert np.isclose(detail.incoming_transport_cost.sum(), summary.ot_distance)
        assert detail.sort_values("cost_rank").incoming_transport_cost.is_monotonic_decreasing


def test_ot_optimum_against_independent_linear_program(result):
    """用 SciPy HiGHS 独立复核一个真实小样本岗位的最优目标值。"""
    detail = result["details"].query("cohort == 'deduplicated' and scenario == 'required' and job_category == 'Data Analyst'")
    n = len(detail)
    constraints = sp.vstack([sp.kron(sp.eye(n), np.ones((1, n))), sp.kron(np.ones((1, n)), sp.eye(n))]).tocsr()
    solution = linprog(result["cost"].ravel(), A_eq=constraints,
                       b_eq=np.r_[detail.supply_share, detail.demand_share], bounds=(0, None), method="highs")
    assert solution.success
    plan = result["plans"][("deduplicated", "required", "Data Analyst")]
    assert np.isclose(solution.fun, (plan * result["cost"]).sum(), atol=1e-9)


def test_catalog_coverage_ceiling(result):
    """全选修的目录覆盖不能低于必修；清零基础供给只能降低目录覆盖。"""
    pivot = result["summary"].pivot(index=["cohort", "job_category"], columns="scenario", values="direct_coverage")
    assert (pivot.required_electives >= pivot.required).all()
    assert (pivot.required_electives_no_foundation >= pivot.required_no_foundation).all()
    assert (pivot.required >= pivot.required_no_foundation).all()
    assert (pivot.required_electives >= pivot.required_electives_no_foundation).all()
    assert ((pivot >= 0) & (pivot <= 1)).all().all()


def test_csv_animation_roundtrip(small, result, tmp_path):
    """完整导出并重读 40 份动画 CSV，验证节点顺序、精度和同名说明。"""
    export_results(small, result, tmp_path, 16, {})
    manifest = pd.read_csv(tmp_path / "transport_index.csv")
    cost = pd.read_csv(tmp_path / "group_distance_matrix.csv", index_col=0)
    for row in manifest.itertuples():
        path = tmp_path / row.plan_csv
        plan = pd.read_csv(path, index_col=0)
        assert plan.index.equals(cost.index) and plan.columns.equals(cost.columns)
        original = result["plans"][(row.cohort, row.scenario, row.job_category)]
        np.testing.assert_allclose(plan, original, atol=1e-15)
        assert np.isclose((plan.to_numpy() * cost.to_numpy()).sum(), row.ot_distance, atol=1e-12)
        assert (path.parent / "../../.." / "group_distance_matrix.csv").resolve().is_file()
    for path in tmp_path.rglob("*.csv"):
        assert path.with_suffix(".md").is_file()
    assert "16 维 SVD" in (tmp_path / "conclusions_zh.md").read_text(encoding="utf-8")


def test_degenerate_inputs_fail():
    """无共现、零组向量或未归一化边际必须报错。"""
    with pytest.raises(ValueError, match="没有技能共现"):
        skill_embeddings(sp.eye(3), 2)
    with pytest.raises(ValueError, match="零向量"):
        group_distances(np.zeros((3, 2)), [[0], [1]])
    with pytest.raises(ValueError, match="归一化"):
        solve_transport(np.array([1., 1.]), np.array([.5, .5]), np.eye(2))
