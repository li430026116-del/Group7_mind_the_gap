"""CPU-only verification of frozen Qwen results and losslessly cached vectors.

No encoder is imported. Recompute Hungarian matching, cosine silhouette and
timing ratios from original GPU run outputs. Timing itself is historical.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.metrics import silhouette_score
from sklearn.metrics.pairwise import cosine_distances
from threadpoolctl import threadpool_limits


def run(cache, out):
    out.mkdir(parents=True, exist_ok=True)
    for row in json.loads((cache / 'manifest.json').read_text()):
        if hashlib.sha256((cache / row['path']).read_bytes()).hexdigest() != row['sha256']:
            raise ValueError(f"Cache hash mismatch: {row['path']}")
    base = cache / 'results'
    config = json.loads((base / 'run_metadata.json').read_text(encoding='utf-8'))
    assert config['protocol']['k'] == 8 and config['protocol']['seeds'] == [0, 1, 2, 3, 4]
    assert config['protocol']['model'] == 'Qwen/Qwen3-Embedding-0.6B' and not config['smoke_only']
    sampling = pd.read_csv(base / 'sampling.csv')
    sample = sampling.query("cohort == 'deduplicated' and type == 'silhouette'").sort_values('position').row_index.to_numpy()
    result, rows = {}, []
    for form in ['skills', 'descriptions']:
        ids = json.loads((cache / form / 'rows.json').read_text())
        positions = {v: i for i, v in enumerate(ids)}
        x = np.vstack([np.load(p)['vectors'] for p in sorted((cache / form).glob('vectors_*.npz'))])
        assert x.shape == (len(ids), 1024) and np.isfinite(x).all()
        dist = cosine_distances(x[[positions[int(v)] for v in sample]])
        np.fill_diagonal(dist, 0)
        assignments = pd.read_csv(base / form / 'assignments.csv').query("cohort == 'deduplicated'")
        metrics = pd.read_csv(base / form / 'metrics.csv').query("cohort == 'deduplicated'")
        fractions = []
        for seed in range(5):
            subset = assignments.query('seed == @seed')
            k = subset.query("method == 'knlpmeans'").set_index('row_index').cluster
            b = subset.query("method == 'embedding_kmeans'").set_index('row_index').cluster.reindex(k.index)
            assert len(k) == 9548 and not b.isna().any() and k.index.is_unique
            counts = pd.crosstab(k, b).to_numpy()
            i, j = linear_sum_assignment(-counts)
            fraction = float(counts[i, j].sum() / len(k))
            fractions.append(fraction)
            for method, labels in [('knlpmeans', k), ('embedding_kmeans', b)]:
                sil = float(silhouette_score(dist, labels.loc[sample], metric='precomputed'))
                old = float(metrics.query('seed == @seed and method == @method').silhouette_embedding_cosine.iloc[0])
                np.testing.assert_allclose(sil, old, rtol=0, atol=2e-6)
                rows.append({'form': form, 'seed': seed, 'method': method, 'n': len(k),
                             'matched_fraction': fraction, 'silhouette': sil, 'historical_silhouette': old})
        times = metrics.groupby('method').fit_seconds.mean()
        result[form] = {'n': 9548, 'k': 8, 'seeds': list(range(5)), 'match_min': min(fractions),
            'match_max': max(fractions), 'fit_overhead_percent': float(100 * (times.knlpmeans / times.embedding_kmeans - 1)),
            'timing_source': 'historical fit_seconds, excluding encoding; not a fresh CPU benchmark'}
    pd.DataFrame(rows).to_csv(out / 'seed_verification.csv', index=False)
    (out / 'cached_results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    (out / 'README.md').write_text('CPU 主流程验证缓存哈希，并从原始向量与簇分配重算轮廓和匈牙利匹配；不重新编码或重新拟合 k-NLPmeans。拟合时间是原运行测量值，硬件相关。完整重新拟合命令见根目录 README。\n', encoding='utf-8')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache', type=Path, default=Path('cache/qwen'))
    p.add_argument('--output', type=Path, default=Path('outputs/reproduction/knlpmeans'))
    a = p.parse_args()
    with threadpool_limits(limits=1):
        run(a.cache, a.output)
