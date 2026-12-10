"""Redraw published Chapter 4 figures; no fitting or network score computation.
Cluster means are restored from frozen TF-IDF and assignments with user approval.
"""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
from scipy.sparse import load_npz
import matplotlib.colors as colors
import networkx as nx
import make_figures as m

ROOT=m.ROOT
BASE=ROOT/'outputs/submission/02_market'

def main():
    m.configure()
    sources=[BASE/'clustering/cluster_top_skills.csv',BASE/'clustering/cluster_assignments.csv',BASE/'network/skill_network_scores.csv',BASE/'network/skill_network_edges.csv',ROOT/'data/processed/job_skill_tfidf_matrix.npz',ROOT/'data/processed/job_skill_matrix_columns.csv']
    before={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    pp=pd.read_csv(sources[0]); assignments=pd.read_csv(sources[1])
    cols=pd.read_csv(sources[5]).canonical_skill.tolist()
    z=load_npz(sources[4])
    skills=list(dict.fromkeys(pp.loc[pp['rank']<=5,'skill']))
    a=[]; sizes=[]
    for cl in range(8):
        rows=assignments.loc[assignments.cluster.eq(cl),'row_index'].to_numpy()
        size=int(pp.loc[pp.cluster.eq(cl),'size'].iloc[0]); assert len(rows)==size
        center=np.asarray(z[rows].mean(axis=0)).ravel()
        for row in pp.loc[pp.cluster.eq(cl)].itertuples():
            assert np.isclose(center[cols.index(row.skill)],row.mean_tfidf,atol=1e-10)
        a.append(center[[cols.index(s) for s in skills]]); sizes.append(size)
    a=np.array(a)
    fig,ax=m.plt.subplots(figsize=(6,3.7))
    fig.subplots_adjust(left=.17,right=.88,bottom=.49,top=.97)
    cmap=colors.LinearSegmentedColormap.from_list('teal',['#FFFFFF','#BFD8D7',m.OUR_COLOR])
    mesh=ax.pcolormesh(np.arange(len(skills)+1),np.arange(9),a,cmap=cmap,shading='flat',rasterized=False)
    ax.set(ylim=(8,0),xticks=np.arange(len(skills))+.5,xticklabels=skills,yticks=np.arange(8)+.5,yticklabels=[f'C{i} (n={s})' for i,s in enumerate(sizes)])
    ax.tick_params(length=0)
    m.plt.setp(ax.get_xticklabels(),rotation=65,ha='right',fontsize=7)
    cb=fig.colorbar(mesh,ax=ax,fraction=.035,pad=.03,label='Mean TF-IDF')
    cb.solids.set_rasterized(False)
    m.save(fig,'fig_clusters.pdf')
    numbers=['fig_clusters.pdf','Sources: published clustering/cluster_top_skills.csv; cluster_assignments.csv; data/processed/job_skill_tfidf_matrix.npz; job_skill_matrix_columns.csv','User-approved restoration: means of existing TF-IDF rows under frozen assignments; verified against ALL 120 published mean_tfidf entries (absolute tolerance 1e-10). No clustering rerun.','Cluster | n']+[f'C{i} | {s}' for i,s in enumerate(sizes)]
    numbers+=['Heatmap skill order: '+', '.join(skills),'Full heatmap values (mean TF-IDF):']+[f'C{i} | '+' | '.join(f'{v:.12g}' for v in row) for i,row in enumerate(a)]
    tab=pd.read_csv(sources[2]); top=tab.nlargest(30,'pagerank').copy(); names=set(top.skill)
    edges=pd.read_csv(sources[3]); edges=edges.loc[edges.skill_a.isin(names)&edges.skill_b.isin(names)&edges.cooccurrence.ge(200)]
    # Match the original circular order: community, then original matrix column index.
    ordered=sorted(names,key=lambda s:(int(top.set_index('skill').loc[s,'skill_group']),cols.index(s)))
    pos=nx.circular_layout(ordered)
    fig,ax=m.plt.subplots(figsize=(6,5.1));fig.subplots_adjust(left=.02,right=.98,bottom=.02,top=.91)
    palette={0:'#506A7D',1:'#607B69',2:'#8B7D53'}
    for row in edges.itertuples():
        xy=np.array([pos[row.skill_a],pos[row.skill_b]])
        ax.plot(xy[:,0],xy[:,1],color='#777777',alpha=.18,lw=row.cooccurrence/1000,zorder=1)
    for row in top.itertuples():
        ax.scatter(*pos[row.skill],s=75+row.frequency/20,c=palette[row.skill_group],alpha=.9,zorder=2,linewidths=.4,edgecolors='white')
    # Separate label columns on each side; enforce a minimum vertical gap.
    for side in [-1,1]:
        group=sorted([s for s in ordered if (1 if pos[s][0]>=0 else -1)==side],key=lambda s:pos[s][1])
        ys=np.array([pos[s][1]*1.1 for s in group])
        for i in range(1,len(ys)): ys[i]=max(ys[i],ys[i-1]+.12)
        ys-= (ys[0]+ys[-1])/2
        for skill,yy in zip(group,ys):
            x,y=pos[skill]
            ax.annotate(skill,xy=(x,y),xytext=(side*1.18,yy),ha='left' if side>0 else 'right',va='center',fontsize=8,arrowprops={'arrowstyle':'-','color':'#AAAAAA','lw':.45},zorder=3)
    themes={0:'Analytics/operations',1:'ML/engineering',2:'Governance'}
    fig.legend(handles=[m.Line2D([],[],marker='o',ls='',color=palette[g],label=themes[g]) for g in themes],loc='upper center',ncol=3,frameon=False,columnspacing=.9,handletextpad=.3)
    ax.set(xlim=(-2.1,2.1),ylim=(-1.3,1.3));ax.axis('off');m.save(fig,'fig_network.pdf')
    numbers+=['','fig_network.pdf','Sources: published network/skill_network_scores.csv; skill_network_edges.csv; matrix column order from data/processed/job_skill_matrix_columns.csv','Top 30 by saved PageRank; visible edges >=200 saved cooccurrences; saved Louvain community IDs; no scores or communities recomputed.',f'Visible edges: {len(edges)}','Community theme mapping and evidence (all displayed member skills):']
    for g in themes:
        numbers.append(f'{g} = {themes[g]}: '+', '.join(top.loc[top.skill_group.eq(g),'skill']))
    numbers+=['Skill | frequency | PageRank | saved community']+[f'{r.skill} | {r.frequency} | {r.pagerank:.15g} | {r.skill_group}' for r in top.itertuples()]
    m.update_numbers(numbers,['fig_clusters.pdf','fig_network.pdf'])
    assert all(hashlib.sha256(p.read_bytes()).hexdigest()==h for p,h in before.items())
    print('Chapter 4 PDFs exported; all source hashes unchanged; all published cluster means matched.')

if __name__=='__main__': main()
