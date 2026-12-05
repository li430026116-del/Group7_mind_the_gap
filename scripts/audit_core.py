"""Independently recount Slides 3--6, 9 and 11 from read-only source tables."""
from pathlib import Path
import argparse, hashlib, json
import numpy as np
import pandas as pd
from scipy import sparse
p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--root', type=Path, default=Path('.'))
p.add_argument('--output', type=Path, default=Path('outputs/reproduction/core'))
args = p.parse_args()
ROOT, OUT = args.root, args.output
OUT.mkdir(parents=True, exist_ok=True)
def dump(value, name):
    (OUT / name).write_text(json.dumps(value,ensure_ascii=False,indent=2,default=lambda x: x.item() if isinstance(x,np.generic) else str(x)),encoding='utf8')

def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):
            h.update(b)
    return h.hexdigest()

def core():
    jobs = pd.read_csv(ROOT/'data/processed/cleaned_jobs.csv')
    rows = pd.read_csv(ROOT/'data/processed/job_skill_matrix_rows.csv')
    labels = pd.read_csv(ROOT/'data/processed/job_category_labels.csv')
    cols = pd.read_csv(ROOT/'data/processed/job_skill_matrix_columns.csv')
    B = sparse.load_npz(ROOT/'data/processed/job_skill_binary_matrix.npz').tocsr()
    assert rows.job_link.equals(jobs.job_link) and rows.job_link.equals(labels.job_link)
    assert B.shape == (len(rows),len(cols))
    assert not B[rows.skills_missing.to_numpy()].nnz
    n = len(jobs)
    raw = pd.read_csv(ROOT/'data/raw/job_postings.csv')
    raw_skills = pd.read_csv(ROOT/'data/raw/job_skills.csv',keep_default_na=False).set_index('job_link').loc[rows.job_link]
    freq = pd.read_csv(ROOT/'data/processed/skill_frequency.csv')
    tx = pd.read_csv(ROOT/'data/processed/cleaned_skill_transactions.csv',usecols=['job_link','canonical_skill'])
    canonical = tx.groupby('canonical_skill').job_link.nunique().sort_values(ascending=False)
    log = pd.read_csv(ROOT/'data/processed/skill_exclusion_log.csv')
    group_sizes = jobs.summary_group_id.value_counts()
    e = {'n':n,'date_min':raw.first_seen.min(),'date_max':raw.first_seen.max(),
         'countries':raw.search_country.value_counts().to_dict(),'levels':raw.job_level.value_counts().to_dict(),
         'raw_normalized_labels':len(freq),'raw_singletons':int(freq.job_count.eq(1).sum()),
         'canonical_labels':len(canonical),'canonical_singletons':int(canonical.eq(1).sum()),
         'selected_n':int(canonical.ge(50).sum()),'threshold':50,'nnz':B.nnz,'density_percent':B.nnz/np.prod(B.shape)*100,
         'exclude_occurrences':int(log.action.eq('exclude').sum()),'exclude_labels':log.loc[log.action.eq('exclude'),'canonical_skill'].nunique(),
         'review_occurrences':int(log.action.eq('retain_for_review').sum()),'review_labels':log.loc[log.action.eq('retain_for_review'),'canonical_skill'].nunique(),
         'duplicate_group_n':int(group_sizes.gt(1).sum()),'duplicate_jobs':int(group_sizes[group_sizes.gt(1)].sum()),
         'duplicate_excess':int((group_sizes-1).sum()),'max_description_n':int(group_sizes.max()),
         'category_counts':labels.job_category.value_counts().to_dict(),'status_counts':labels.classification_status.value_counts().to_dict(),
         'rule_match_at_least_one':int(labels.matched_category_count.ge(1).sum()),
         'communication_before_rank':int(freq.reset_index().query("skill == 'communication'")['index'].iloc[0])+1,
         'communication_after_rank':int(list(canonical.index).index('communication'))+1,
         'skills':{s:{'count':int(canonical[s]),'percent':float(canonical[s]/n*100)} for s in ['python','sql','communication','data analysis','machine learning','data visualization','project management','aws','data engineering','tableau']}}
    lookup = dict(zip(cols.canonical_skill,cols.column_index))
    tableau = B[:,lookup['tableau']].toarray().ravel().astype(bool)
    viz = B[:,lookup['data visualization']].toarray().ravel().astype(bool)
    da = labels.job_category.eq('Data Analyst').to_numpy()
    keep = ~rows.skills_missing.to_numpy()
    e['tableau_viz'] = {name:{'joint':int((m & tableau & viz).sum()),'tableau':int((m & tableau).sum()),'conditional_percent':float((m & tableau & viz).sum()/(m & tableau).sum()*100)} for name,m in [('DA',da & keep),('other',~da & keep)]}
    # Distinguish one 53-posting template from the count of inconsistent template groups.
    rawsets = raw_skills.job_skills.map(lambda s:tuple(sorted({v.strip().casefold() for v in s.split(',') if v.strip()})))
    signatures = pd.DataFrame({'summary':jobs.summary_group_id,'raw_text':raw_skills.job_skills.to_numpy(),'raw_set':rawsets.to_numpy(),
                               'selected_set':[tuple(sorted(B[i].indices)) for i in range(n)]})
    e['inconsistent_summary_groups'] = {c:int(signatures.groupby('summary')[c].nunique().gt(1).sum()) for c in ['raw_text','raw_set','selected_set']}
    special = jobs.summary_group_id.eq(jobs.iloc[4719].summary_group_id)
    e['lof_example_4719']={'postings':int(special.sum()),'raw_skill_texts':int(signatures.loc[special,'raw_text'].nunique()),'selected_sets':int(signatures.loc[special,'selected_set'].nunique())}
    valid = np.flatnonzero(B.getnnz(axis=1)>0)
    e['cohorts']={'ot_deduplicated':int((~rows.skills_missing & ~jobs.summary_group_id.duplicated()).sum()),
                  'clustering_full':len(valid),'clustering_deduplicated':int((~jobs.iloc[valid].summary_group_id.duplicated()).sum())}
    dump(e,'core_evidence.json')
    return rows,jobs,labels,B,cols


core()
