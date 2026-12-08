"""Execute the preregistered statistic on the first 36 anonymized responses.

The issued questionnaire omitted one attention item. The unavailable flag is
reported separately, never silently treated as an observed pass.
"""
import argparse
import json
from pathlib import Path
from collections import Counter

import numpy as np
import pandas as pd
import ot
from threadpoolctl import threadpool_limits

IDS = ['python', 'sql', 'r', 'excel', 'tableau', 'aws', 'spark',
       'machine_learning', 'deep_learning', 'statistics']
ROLES = ['Data Analyst', 'Data Scientist', 'Data Engineer', 'ML Engineer']


def analyze(values, demand, cost, course, out, name):
    """Respondent-wise permutations with independent seed 42 for each test."""
    memo = {}
    def profile(v):
        key = tuple(map(int, v))
        if key not in memo:
            a = np.asarray(key, float) / sum(key)
            ds = [float(np.sum(ot.emd(a, b, cost) * cost)) for b in demand]
            memo[key] = np.array([*ds, float(np.sum(ot.emd(a, course, cost) * cost))])
        return memo[key]
    observed = np.array([profile(v) for v in values])
    gap = observed[:, 2] - observed[:, 1]
    statistic = float(gap.mean())
    rng = np.random.default_rng(42)
    null = []
    for _ in range(10000):
        d = np.array([profile(rng.permutation(v)) for v in values])
        g = d[:, 2] - d[:, 1]
        null.append([g.mean(), (g > 0).mean(), d[:, 4].mean()])
    null = np.array(null)
    exceed = int((null[:, 0] >= statistic).sum())
    # Separate RNG stream: adding bootstrap reporting cannot change permutation draws.
    rng = np.random.default_rng(42)
    boot = gap[rng.integers(len(values), size=(10000, len(values)))].mean(1)
    pd.DataFrame(null, columns=['T', 'fraction_DE_farther', 'course_distance']).to_csv(out / f'{name}_permutations.csv', index=False)
    pd.DataFrame({'T': boot}).to_csv(out / f'{name}_bootstrap.csv', index=False)
    result = {'n': len(values), 'T': statistic, 'T_bootstrap95': np.quantile(boot, [.025, .975]).tolist(),
        'extreme': exceed, 'p': (exceed + 1) / 10001, 'permutations': 10000,
        'null_mean': float(null[:, 0].mean()), 'null95': np.quantile(null[:, 0], [.025, .975]).tolist(),
        'observed_fraction_DE_farther': float((gap > 0).mean()),
        'null_fraction_DE_farther': float(null[:, 1].mean()),
        'mean_distances': dict(zip(ROLES, observed[:, :4].mean(0).tolist())),
        'observed_course_distance': float(observed[:, 4].mean()),
        'null_course95': np.quantile(null[:, 2], [.025, .975]).tolist()}
    return result, observed


def run(root, ot_dir, out):
    out.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(root / 'inputs/survey_first36.csv', keep_default_na=False)
    if len(data) != 36 or not np.array_equal(data.response_id, np.arange(1, 37)):
        raise ValueError('Only the first 36 sequential responses may enter this analysis')
    x = data[IDS].to_numpy(int)
    if not np.isin(x, [0, 1, 2]).all():
        raise ValueError('Invalid self-assessment score')
    flags = np.column_stack([data.nnr.to_numpy() > 0,
        data.seconds.to_numpy() < data.seconds.median() / 3, np.ptp(x, axis=1) == 0])
    population = data.major.ne('其他') & data.year.ne('大一')
    nonzero = x.sum(1) > 0
    main = (flags.sum(1) < 2) & population.to_numpy() & nonzero
    quality = pd.DataFrame({'response_id': data.response_id, 'flag_nnr': flags[:, 0],
        'flag_fast': flags[:, 1], 'flag_uniform': flags[:, 2], 'attention_check_available': False,
        'eligible_major_year': population, 'nonzero': nonzero, 'main': main})
    quality.to_csv(out / 'quality_flags.csv', index=False)
    cost = pd.read_csv(ot_dir / 'group_distance_matrix.csv', index_col=0).loc[IDS, IDS].to_numpy()
    demand = pd.read_csv(ot_dir / 'demand_by_group.csv')
    def vectors(cohort):
        ds = [demand.loc[demand.cohort.eq(cohort) & demand.job_category.eq(c)].set_index('group_id').loc[IDS].demand_rate.to_numpy() for c in ROLES]
        return [d / d.sum() for d in ds]
    supply = pd.read_csv(ot_dir / 'supply_by_group.csv').query("scenario == 'required'").set_index('group_id').loc[IDS]['count'].to_numpy()
    supply = supply / supply.sum()
    counts = Counter(v for text in data.market_top3 for v in text.split('┋'))
    result = {'n': len(data), 'main_n': int(main.sum()), 'nonzero_n': int(nonzero.sum()),
        'population_n': int(population.sum()), 'median_seconds': float(data.seconds.median()),
        'quality_flag_counts': dict(zip(['nnr', 'fast', 'uniform'], flags.sum(0).tolist())),
        'excluded_two_flags': int((flags.sum(1) >= 2).sum()),
        'q3_counts': dict(counts), 'q3_percent': {k: 100 * v / len(data) for k, v in counts.items()},
        'deviations': ['Issued questionnaire omits the preregistered instructed-response attention item; three observable flags used.',
                       'All-valid robustness includes all 34 nonzero respondents regardless of major/year/quality flags.'], 'tests': {}}
    course_rows = []
    all_supply = pd.read_csv(ot_dir / 'supply_by_group.csv')
    for scenario in ['required', 'required_electives']:
        a = all_supply.loc[all_supply.scenario.eq(scenario)].set_index('group_id').loc[IDS]['count'].to_numpy()
        a = a / a.sum()
        course_rows.append({'profile': scenario, **{role: float(ot.emd2(a, b, cost))
            for role, b in zip(ROLES, vectors('deduplicated'))}})
    observed_main = None
    for name, values, cohort in [('main', x[main], 'deduplicated'), ('all_nonzero', x[nonzero], 'deduplicated'),
                               ('binary', np.minimum(x[main], 1), 'deduplicated'), ('full_demand', x[main], 'full')]:
        result['tests'][name], observed = analyze(values, vectors(cohort), cost, supply, out, name)
        if name == 'main':
            observed_main = observed
        print(name, result['tests'][name]['p'], flush=True)
    course_rows.append({'profile': 'students_main_mean', **result['tests']['main']['mean_distances']})
    pd.DataFrame(course_rows).to_csv(out / 'student_course_comparison.csv', index=False)
    descriptions = data.loc[main, ['response_id', 'target_role', 'year', 'internship']].reset_index(drop=True)
    for i, role in enumerate(ROLES):
        descriptions[role] = observed_main[:, i]
    descriptions.to_csv(out / 'main_distances.csv', index=False)
    groups = []
    for field in ['target_role', 'year', 'internship']:
        for label, group in descriptions.groupby(field):
            row = {'field': field, 'group': label, 'n': len(group), 'suppressed': field == 'target_role' and len(group) < 10}
            if not row['suppressed']:
                row.update({r: float(group[r].mean()) for r in ROLES})
            groups.append(row)
    pd.DataFrame(groups).to_csv(out / 'descriptive_groups.csv', index=False)
    rng = np.random.default_rng(42)
    draws = rng.integers(0, 3, size=(3000, 10))
    bs = vectors('deduplicated')
    random_gaps = [float(ot.emd2(a / a.sum(), bs[2], cost) - ot.emd2(a / a.sum(), bs[1], cost))
                   for a in draws if a.sum() > 0]
    result['random_profiles'] = {'draws': 3000, 'nonzero': len(random_gaps), 'seed': 42,
                                 'DS_closer_percent': 100 * float(np.mean(np.array(random_gaps) > 0))}
    pd.DataFrame({'DE_minus_DS': random_gaps}).to_csv(out / 'random_profiles.csv', index=False)
    freq = pd.read_csv(root / 'data/processed/selected_skill_frequency.csv').set_index('canonical_skill')
    tokens = ['python', 'sql', 'r', 'excel', 'tableau', 'aws', 'spark', 'machine learning',
              'deep learning', 'statistical analysis', 'communication', 'project management']
    market = freq.loc[tokens, ['distinct_job_count', 'percent_all_jobs']].copy()
    market['rank'] = market.distinct_job_count.rank(ascending=False, method='min').astype(int)
    market.to_csv(out / 'market_12_literal_mapping.csv')
    result['market_mapping_limitation'] = 'No original Q3-to-market mapping found. Literal statistical analysis has 594 jobs, below deep learning 604; DL is 11/12, not last. Do not tune mapping to PPT.'
    (out / 'survey_results.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'README.md').write_text('只用脱敏前 36 份；主样本、四项检验和逐次结果见 JSON/CSV。每项置换独立重置 seed=42，10,000 次，单侧加一修正；bootstrap 单独重置 seed=42。缺少指定选项检查的偏离见 docs/survey_deviations.md。目标岗位小组 n<10 不报告组均值。\n', encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, default=Path('.'))
    p.add_argument('--ot', type=Path, default=Path('outputs/reproduction/ot'))
    p.add_argument('--output', type=Path, default=Path('outputs/reproduction/survey'))
    a = p.parse_args()
    with threadpool_limits(limits=1):
        run(a.root, a.ot, a.output)
