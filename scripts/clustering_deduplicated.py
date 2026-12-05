"""Slide 8 sensitivity: exclude zero rows, then first eligible row per template."""
from pathlib import Path
import argparse, os, json
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--root', type=Path, default=Path('.'))
p.add_argument('--output', type=Path, default=Path('outputs/reproduction/deduplicated'))
args = p.parse_args()
ROOT, OUT = args.root, args.output
OUT.mkdir(parents=True, exist_ok=True)
for k in ['OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS']:
    os.environ[k] = '1'
import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.preprocessing import normalize
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from threadpoolctl import threadpool_limits
rows=pd.read_csv(ROOT/'data/processed/job_skill_matrix_rows.csv')
jobs=pd.read_csv(ROOT/'data/processed/cleaned_jobs.csv',usecols=['job_link','summary_group_id'])
cols=pd.read_csv(ROOT/'data/processed/job_skill_matrix_columns.csv')
B=sparse.load_npz(ROOT/'data/processed/job_skill_binary_matrix.npz').tocsr()
assert rows.job_link.equals(jobs.job_link)
# Match the Bonus clustering loader: exclude zero vectors, then first eligible row per group.
eligible=np.flatnonzero(B.getnnz(axis=1)>0)
valid=eligible[~jobs.iloc[eligible].summary_group_id.duplicated().to_numpy()]
X=normalize(B.multiply(cols.idf.to_numpy()),norm='l2',axis=1).tocsr()[valid]
sample=np.sort(np.random.default_rng(4073).choice(len(valid),2000,replace=False))
records=[]
with threadpool_limits(limits=1):
    for k in range(4,9):
        for seed in [4073,17,42,101,2026]:
            model=KMeans(n_clusters=k,n_init=10,max_iter=300,random_state=seed,algorithm='lloyd').fit(X)
            records.append({'k':k,'seed':seed,'inertia':model.inertia_,'cosine_silhouette_sample':silhouette_score(X[sample],model.labels_[sample],metric='cosine')})
        print('deduplicated k',k,flush=True)
r=pd.DataFrame(records)
r.to_csv(OUT/'deduplicated_kmeans_runs.csv',index=False)
s=r.groupby('k').cosine_silhouette_sample.mean().reset_index(name='silhouette_mean')
s.to_csv(OUT/'deduplicated_kmeans_summary.csv',index=False)
(OUT/'deduplicated_clustering_evidence.json').write_text(json.dumps({'n':len(valid),'sample':len(sample),'selected':s.sort_values(['silhouette_mean','k'],ascending=[False,True]).iloc[0].to_dict(),'policy':'exclude zero vectors, then first eligible row in each summary_group_id, matching Bonus loader; retain Part02 unsupervised IDF to isolate cohort change'},indent=2),encoding='utf8')
