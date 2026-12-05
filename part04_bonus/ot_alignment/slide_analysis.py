"""Slides 13--20: exact OT, random curricula, within-role bootstrap and C(27,3).

All new simulations use default_rng(42); cost geometry is fitted once on the
9,656-row cohort. Bootstrap resamples jobs within role, never the cost geometry.
"""
import argparse
from itertools import combinations
import json
from pathlib import Path

import numpy as np
import ot
import pandas as pd
from threadpoolctl import threadpool_limits

from .analysis import analyze, cohort_masks, load_inputs, CATEGORIES
from .experiments import demand_vectors


def table(out, name, records, description):
    """Write a machine-readable table and its denominator/protocol."""
    pd.DataFrame(records).to_csv(out / f'{name}.csv', index=False)
    (out / f'{name}.md').write_text(description + '\n', encoding='utf-8')


def distances(supply, vectors, cost):
    a = np.asarray(supply, float) / np.sum(supply)
    return np.array([ot.emd2(a, b, cost) for b in vectors])


def run(root, out):
    """Recompute baseline and all supplementary protocols without changing inputs."""
    out.mkdir(parents=True, exist_ok=True)
    data = load_inputs(root)
    result = analyze(data)
    ids = data.groups.group_id.tolist()
    vectors = demand_vectors(data, result)
    bs = [vectors['deduplicated', c] for c in CATEGORIES]
    cost = result['cost']
    supply = result['supplies']['required']
    for name, key in [('alignment_summary', 'summary'), ('demand_by_group', 'demand'),
                      ('gaps_by_cost', 'details'), ('cohort_audit', 'audit')]:
        table(out, name, result[key], '原分析四种课程供给 × 两种岗位口径；按技能组提及次数归一化。')
    pd.DataFrame(cost, index=ids, columns=ids).to_csv(out / 'group_distance_matrix.csv')
    table(out, 'supply_by_group', [{'scenario': s, 'group_id': g, 'count': x}
        for s, a in result['supplies'].items() for g, x in zip(ids, a)],
        '每个课程—技能组对应计一份供给；非学分或课时。')
    trials, summary = [], []
    for name, a, allowed in [
        ('no_foundation', result['supplies']['required_no_foundation'], np.arange(27)),
        ('with_foundation', supply, np.arange(27)),
        ('restricted_random', result['supplies']['required_no_foundation'],
         np.array([i for i, g in enumerate(ids) if g not in {'mathematics', 'statistics'}]))]:
        rng = np.random.default_rng(42)
        observed = distances(a, bs, cost)
        draws = np.array([distances(np.bincount(rng.choice(allowed, int(a.sum())), minlength=27), bs, cost)
                          for _ in range(2000)])
        trials.extend({'scenario': name, 'draw': j, 'job_category': c, 'ot_distance': draws[j, i]}
                      for j in range(2000) for i, c in enumerate(CATEGORIES))
        summary.extend({'scenario': name, 'job_category': c, 'supply_units': int(a.sum()),
            'observed': observed[i], 'trials': 2000,
            'better_than_random_percent': 100 * np.mean(observed[i] < draws[:, i])}
            for i, c in enumerate(CATEGORIES))
    table(out, 'random_curricula_draws', trials, '每情景独立重置 default_rng(42)；2,000 次；每份供给独立均匀分配。')
    table(out, 'random_curricula', summary, '胜率为 observed OT < random OT 的比例，严格小于；不是统计检验 p 值。')
    hits = np.column_stack([np.asarray(data.matrix[:, m].astype(float).sum(1)).ravel() > 0 for m in data.members])
    mask = cohort_masks(data)['deduplicated']
    boot, intervals = [], []
    rng = np.random.default_rng(42)
    for i, category in enumerate(CATEGORIES):
        selected = mask & data.labels.job_category.eq(category).to_numpy() & data.labels.classification_status.eq('classified').to_numpy()
        x = hits[selected]
        ds = []
        for j in range(300):
            counts = x[rng.integers(len(x), size=len(x))].sum(0)
            value = float(ot.emd2(supply / supply.sum(), counts / counts.sum(), cost))
            ds.append(value)
            boot.append({'job_category': category, 'draw': j, 'ot_distance': value})
        lo, hi = np.quantile(ds, [.025, .975])
        intervals.append({'job_category': category, 'n_jobs': len(x), 'draws': 300, 'lower95': lo, 'upper95': hi})
    table(out, 'bootstrap_draws', boot, '每岗位类内部按岗位有放回重抽 300 次；供给与代价矩阵固定。')
    table(out, 'bootstrap_intervals', intervals, '95% percentile 区间；单个 default_rng(42)，岗位次序见 analysis.CATEGORIES。')
    best_rows, impacts, sensitivity = [], [], []
    for case in ['baseline', 'spark_required']:
        a = supply.copy()
        ae = result['supplies']['required_electives'].copy()
        if case == 'spark_required':
            # Treat the single existing Spark elective mapping as required teaching:
            # +1 required supply; all-course supply already contains that mapping.
            a[ids.index('spark')] += 1
        before = distances(a, bs, cost)
        rows = []
        for chosen in combinations(range(27), 3):
            augmented = a.copy()
            augmented[list(chosen)] += 1
            ds = distances(augmented, bs, cost)
            rows.append({'groups': '|'.join(ids[i] for i in chosen), 'mean_ot': float(ds.mean()),
                         **{c: d for c, d in zip(CATEGORIES, ds)}})
        candidates = pd.DataFrame(rows).sort_values(['mean_ot', 'groups'], kind='stable')
        assert len(candidates) == 2925
        table(out, f'course_candidates_{case}', candidates, '27 组任取 3 组；各加 1 份供给；五类岗位 OT 距离等权平均。')
        best = candidates.iloc[0]
        best_rows.append({'case': case, 'combinations': len(candidates), 'groups': best.groups,
                         'mean_before': before.mean(), 'mean_after': best.mean_ot,
                         'reduction_percent': 100 * (1 - best.mean_ot / before.mean())})
        for i, c in enumerate(CATEGORIES):
            impacts.append({'case': case, 'job_category': c, 'before': before[i], 'after': best[c],
                            'reduction_percent': 100 * (1 - best[c] / before[i])})
            sensitivity.append({'case': case, 'job_category': c, 'required_ot': before[i],
                'electives_ot': distances(ae, bs, cost)[i],
                'required_coverage': bs[i][a > 0].sum(), 'electives_coverage': bs[i][ae > 0].sum()})
    table(out, 'course_best', best_rows, '完整搜索空间中的全局最优；数值并列按组名稳定排序。')
    table(out, 'course_impacts', impacts, '减少比例 = 1 - 新增课距离 / 原距离。')
    table(out, 'spark_sensitivity', sensitivity, 'Spark 必修敏感性：必修 +1，全部选修供给不重复计 Spark。')
    (out / 'metadata.json').write_text(json.dumps({'seed': 42, 'cohorts': result['cohort_sizes'],
        'courses': len(data.curriculum), 'groups': len(ids), 'required_units': int(supply.sum()),
        'mathematics_units': int(supply[ids.index('mathematics')]),
        'stat_electives': data.curriculum.query("course_type == 'elective'").course_code.str.startswith('STAT').sum().item(),
        'etl_course_coverage': int(data.curriculum.etl_pipelines.sum()),
        'spark_definition': 'Add one required mapping; all-course mapping already contains Spark'}, indent=2), encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path('.'))
    p.add_argument('--output', type=Path, default=Path('outputs/reproduction/ot'))
    args = p.parse_args()
    with threadpool_limits(limits=1):
        run(args.root, args.output)
