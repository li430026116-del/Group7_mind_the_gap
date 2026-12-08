"""固定 PPMI 几何的映射敏感性与新增一门课穷举；只在内存中调整供给。"""

from dataclasses import replace
from itertools import combinations

import numpy as np
import pandas as pd

from .analysis import CATEGORIES, SCENARIOS, solve_transport, supply_counts

MAPPING_CASES = {
    "baseline": ("原映射", {}),
    "medium_0": ("medium 全置 0", {"medium": 0}),
    "medium_1": ("medium 全置 1", {"medium": 1}),
    "low_0": ("low 全置 0", {"low": 0}),
    "low_1": ("low 全置 1", {"low": 1}),
    "medium_low_0": ("medium + low 全置 0", {"medium": 0, "low": 0}),
    "medium_low_1": ("medium + low 全置 1", {"medium": 1, "low": 1}),
}
COURSE_SCENARIOS = ("required", "required_electives")


def validate_evidence(data, evidence: pd.DataFrame) -> None:
    """检查证据与最终映射逐格一致；note/未列格子不擅自变更。"""
    required = {"course_code", "group_id", "value", "confidence"}
    if not required.issubset(evidence.columns):
        raise ValueError("证据表缺少必要字段")
    if evidence.duplicated(["course_code", "group_id"]).any():
        raise ValueError("证据表存在重复课程—技能组格子")
    if not evidence.confidence.isin(["high", "medium", "low", "note"]).all():
        raise ValueError("证据表 confidence 非法")
    if not evidence.value.isin([0, 1]).all():
        raise ValueError("证据表 value 必须为 0/1")
    mapping = data.curriculum.set_index("course_code")
    for row in evidence.itertuples():
        if row.course_code not in mapping.index or row.group_id not in set(data.groups.group_id):
            raise ValueError("证据表引用未知课程或技能组")
        if mapping.loc[row.course_code, row.group_id] != row.value:
            raise ValueError(f"证据与最终映射不一致：{row.course_code}/{row.group_id}")


def mapping_variant(data, evidence: pd.DataFrame, overrides: dict):
    """仅修改指定置信度的证据格子，返回副本和实际改变的格子数。"""
    curriculum = data.curriculum.copy(deep=True)
    changed = 0
    for row in evidence.itertuples():
        if row.confidence in overrides:
            value = overrides[row.confidence]
            if value not in (0, 1):
                raise ValueError("敏感性格子只能设为 0 或 1")
            selected = curriculum.course_code.eq(row.course_code)
            changed += int(curriculum.loc[selected, row.group_id].iloc[0] != value)
            curriculum.loc[selected, row.group_id] = value
    return replace(data, curriculum=curriculum), changed


def demand_vectors(data, result: dict) -> dict:
    """显式按组 ID 对齐需求向量，复用主分析的两种岗位口径。"""
    vectors = {}
    for cohort in ("deduplicated", "full"):
        for category in CATEGORIES:
            subset = result["demand"].query("cohort == @cohort and job_category == @category")
            vectors[(cohort, category)] = subset.set_index("group_id").loc[data.groups.group_id, "demand_share"].to_numpy()
    return vectors


def mapping_sensitivity(data, result: dict, evidence: pd.DataFrame) -> dict:
    """重算七种映射、四种供给、两种样本口径的距离、覆盖和排序。"""
    validate_evidence(data, evidence)
    vectors = demand_vectors(data, result)
    rows, supply_rows, audits = [], [], []
    for case, (_, overrides) in MAPPING_CASES.items():
        variant, changed = mapping_variant(data, evidence, overrides)
        audits.append({"mapping_case": case, "target_cells": int(evidence.confidence.isin(overrides).sum()),
                       "changed_cells": changed})
        for scenario in SCENARIOS:
            supply = supply_counts(variant, scenario)
            for group, count in zip(data.groups.group_id, supply):
                supply_rows.append({"mapping_case": case, "scenario": scenario,
                                    "group_id": group, "supply_count": count, "supply_share": count / supply.sum()})
            for (cohort, category), b in vectors.items():
                _, distance = solve_transport(supply / supply.sum(), b, result["cost"])
                rows.append({"mapping_case": case, "cohort": cohort, "scenario": scenario,
                             "job_category": category, "supply_units": supply.sum(), "ot_distance": distance,
                             "direct_coverage": float(b[supply > 0].sum())})
    summary = pd.DataFrame(rows)
    summary["distance_rank"] = summary.groupby(["mapping_case", "cohort", "scenario"]).ot_distance.rank(method="min").astype(int)
    rankings, de_rows = [], []
    for (cohort, scenario), subset in summary.groupby(["cohort", "scenario"], sort=False):
        baseline = subset.query("mapping_case == 'baseline'").sort_values("ot_distance", kind="stable").job_category.tolist()
        for case, current in subset.groupby("mapping_case", sort=False):
            current = current.sort_values("ot_distance", kind="stable")
            order = current.job_category.tolist()
            rankings.append({"cohort": cohort, "scenario": scenario, "mapping_case": case,
                             "nearest_to_farthest": " < ".join(order), "same_as_baseline": order == baseline,
                             "minimum_adjacent_gap": float(np.diff(current.ot_distance).min())})
    de = summary.query("job_category == 'Data Engineer'").set_index(["mapping_case", "cohort", "scenario"])
    for case in MAPPING_CASES:
        for cohort in ("deduplicated", "full"):
            for suffix in ("", "_no_foundation"):
                first = de.loc[(case, cohort, "required" + suffix)]
                second = de.loc[(case, cohort, "required_electives" + suffix)]
                delta_ot = second.ot_distance - first.ot_distance
                delta_cov = second.direct_coverage - first.direct_coverage
                de_rows.append({"mapping_case": case, "cohort": cohort,
                                "foundation": "excluded" if suffix else "included",
                                "required_ot": first.ot_distance, "electives_ot": second.ot_distance,
                                "ot_change": delta_ot, "required_coverage": first.direct_coverage,
                                "electives_coverage": second.direct_coverage, "coverage_change": delta_cov,
                                "phenomenon_holds": bool(delta_ot > 1e-12 and delta_cov > 1e-12)})
    return {"summary": summary, "rankings": pd.DataFrame(rankings), "de_effect": pd.DataFrame(de_rows),
            "supplies": pd.DataFrame(supply_rows), "audit": pd.DataFrame(audits)}


def enumerate_additions(supply: np.ndarray, group_ids: list[str], max_groups: int = 3):
    """穷举当前基准零供给组的 1–3 元组合，每个入选组恰好增加一次映射。"""
    if not 1 <= max_groups <= 3:
        raise ValueError("新增课程必须覆盖 1 到 3 个技能组")
    eligible = sorted(np.flatnonzero(supply == 0), key=lambda i: group_ids[i])
    for k in range(1, min(max_groups, len(eligible)) + 1):
        for chosen in combinations(eligible, k):
            added = supply.copy()
            added[list(chosen)] += 1
            yield tuple(group_ids[i] for i in chosen), added


def single_course_search(data, result: dict) -> dict:
    """五类岗位等权目标的精确穷举；按去重样本选择，在 full 上评估同一组合。"""
    vectors = demand_vectors(data, result)
    ids = data.groups.group_id.tolist()
    names = data.groups.set_index("group_id").display_name.to_dict()
    baseline = result["summary"].set_index(["cohort", "scenario", "job_category"])
    candidates, eligible_rows = [], []
    for scenario in COURSE_SCENARIOS:
        supply = supply_counts(data, scenario)
        for group, count in zip(ids, supply):
            eligible_rows.append({"scenario": scenario, "group_id": group, "display_name": names[group],
                                  "baseline_supply_count": count, "eligible": bool(count == 0)})
        for chosen, added in enumerate_additions(supply, ids):
            for cohort in ("deduplicated", "full"):
                row = {"scenario": scenario, "cohort": cohort, "k": len(chosen),
                       "group_ids": "|".join(chosen), "group_names": " + ".join(names[g] for g in chosen),
                       "supply_before": supply.sum(), "supply_after": added.sum()}
                after, before, changes = [], [], []
                for category in CATEGORIES:
                    b = vectors[(cohort, category)]
                    _, distance = solve_transport(added / added.sum(), b, result["cost"])
                    original = baseline.loc[(cohort, scenario, category)]
                    slug = category.lower().replace(" ", "_")
                    row[f"ot_after__{slug}"] = distance
                    row[f"ot_reduction__{slug}"] = original.ot_distance - distance
                    row[f"coverage_after__{slug}"] = float(b[added > 0].sum())
                    after.append(distance)
                    before.append(original.ot_distance)
                    changes.append(original.ot_distance - distance)
                row.update(mean_ot_before=float(np.mean(before)), mean_ot_after=float(np.mean(after)),
                           mean_ot_reduction=float(np.mean(changes)),
                           improved_categories=int((np.array(changes) > 1e-12).sum()),
                           worsened_categories=int((np.array(changes) < -1e-12).sum()))
                candidates.append(row)
    candidates = pd.DataFrame(candidates).sort_values(
        ["scenario", "cohort", "mean_ot_after", "k", "group_ids"], kind="stable").reset_index(drop=True)
    candidates["rank_in_cohort"] = candidates.groupby(["scenario", "cohort"]).cumcount() + 1
    candidates["rank_within_k"] = candidates.groupby(["scenario", "cohort", "k"]).cumcount() + 1
    best, impacts = [], []
    for scenario in COURSE_SCENARIOS:
        main = candidates.query("scenario == @scenario and cohort == 'deduplicated'")
        for k, by_k in main.groupby("k", sort=True):
            minimum = by_k.mean_ot_after.min()
            # 1e-12 内视为数值并列，按组 ID 字典序固定选择；不声称唯一最优。
            ties = by_k[abs(by_k.mean_ot_after - minimum) <= 1e-12].sort_values("group_ids")
            selected_id = ties.iloc[0].group_ids
            for cohort in ("deduplicated", "full"):
                evaluation = candidates.query("scenario == @scenario and cohort == @cohort and group_ids == @selected_id").iloc[0]
                entry = evaluation.to_dict()
                entry.update(selection_cohort="deduplicated", is_best_overall=bool(abs(minimum - main.mean_ot_after.min()) <= 1e-12),
                             selection_ties=len(ties), runner_up_gap=float(by_k.iloc[1].mean_ot_after - minimum) if len(by_k) > 1 else np.nan)
                best.append(entry)
                for category in CATEGORIES:
                    original = baseline.loc[(cohort, scenario, category)]
                    slug = category.lower().replace(" ", "_")
                    after = evaluation[f"ot_after__{slug}"]
                    coverage = evaluation[f"coverage_after__{slug}"]
                    impacts.append({"scenario": scenario, "cohort": cohort, "k": k, "group_ids": selected_id,
                                    "is_best_overall": entry["is_best_overall"], "job_category": category,
                                    "ot_before": original.ot_distance, "ot_after": after,
                                    "ot_reduction": original.ot_distance - after,
                                    "relative_reduction": (original.ot_distance - after) / original.ot_distance,
                                    "coverage_before": original.direct_coverage, "coverage_after": coverage,
                                    "coverage_change": coverage - original.direct_coverage})
    return {"candidates": candidates, "best": pd.DataFrame(best), "impacts": pd.DataFrame(impacts),
            "eligible": pd.DataFrame(eligible_rows)}
