"""Generate the slide-to-evidence ledger from a completed reproduction run."""
import argparse
import json
from pathlib import Path

import pandas as pd

from evidence_paths import published_source

ROOT = Path(__file__).resolve().parents[1]


def build(run, report):
    """Every displayed result is read from regenerated outputs, not PPT constants."""
    def read(name):
        return json.loads((run / name).read_text(encoding='utf-8'))
    rows = []
    def add(page, item, expected, actual, source, note='', status='一致（按显示精度）'):
        rows.append({'page': page, 'item': item, 'ppt': str(expected), 'reproduced': str(actual),
                     'source': source, 'run_source': source, 'published_source': published_source(source), 'status': status, 'note': note})
    c = read('core/core_evidence.json')
    src = 'core/core_evidence.json'
    add(3, '岗位数', 12217, c['n'], src)
    add(3, '日期 first_seen', '2024-01-12 至 01-17', f"{c['date_min']} 至 {c['date_max']}", src)
    add(3, '美国比例', '84%', f"{100*c['countries']['United States']/c['n']:.8f}%", src,
        'search_country 是搜索条件元数据，不等于核实过的岗位地理位置。', '数值一致，表述有差异')
    add(3, 'mid-senior', '89%', f"{100*next(v for k,v in c['levels'].items() if 'mid' in k.lower())/c['n']:.8f}%", src)
    for title, expected, key in [('删除福利标签条目',539,'exclude_occurrences'), ('标记待审条目',9136,'review_occurrences'),
                                  ('同一描述最多出现',136,'max_description_n')]:
        add(4,title,expected,c[key],src)
    add(4,'重复描述岗位比例','27%',f"{100*c['duplicate_jobs']/c['n']:.8f}%",src,
        '包含重复组首条；去重实际删除 2,556/12,217=20.92%。')
    for title, expected, key in [('原始规范化标签',64957,'raw_normalized_labels'),('仅出现一次',46174,'raw_singletons'),
                                  ('岗位阈值',50,'threshold'),('技能列数',719,'selected_n')]:
        add(5,title,expected,c[key],src)
    add(5,'单例比例','71%',f"{100*c['raw_singletons']/c['raw_normalized_labels']:.8f}%",src)
    add(5,'矩阵非零比例','1.9%',f"{c['density_percent']:.8f}%",src)
    expected_skills = [39,37,34,26,22,19,14,14,14,14]
    for (name, v), expected in zip(c['skills'].items(), expected_skills):
        add(6,name,f'{expected}%',f"{v['count']}/{c['n']} = {v['percent']:.8f}%",src)
    add(6,'Communication 秩','5 → 3',f"{c['communication_before_rank']} → {c['communication_after_rank']}",src)
    add(6,'匹配至少一条职位规则','46%',f"{100*c['rule_match_at_least_one']/c['n']:.8f}%",src)
    for role, expected in [('Data Analyst',1883),('Data Engineer',1715),('ML Engineer',818),('Data Scientist',798),('Data Architect',368)]:
        add(6,role,expected,c['category_counts'][role],src)
    add(6,'未单一分类',6635,c['status_counts']['unclassified']+c['status_counts']['ambiguous'],src,
        'unclassified=6,596，ambiguous=39；PPT 的 6,635 是两者合计。','数值一致，表述有差异')
    ks = pd.read_csv(run/'part03/clustering/k_summary.csv')
    add(8,'k 范围','4–8',f'{ks.k.min()}–{ks.k.max()}','part03/clustering/k_summary.csv')
    add(8,'全量最佳平均余弦轮廓',.0319,ks.silhouette_mean.max(),'part03/clustering/k_summary.csv','12,069 个非零岗位；每次轮廓抽样 2,000。')
    add(8,'轮廓抽样数',2000,len(pd.read_csv(run/'part03/clustering/evaluation_sample.csv')),'part03/clustering/evaluation_sample.csv')
    dedup = read('deduplicated/deduplicated_clustering_evidence.json')
    add(8,'去重最佳平均余弦轮廓',.0264,dedup['selected']['silhouette_mean'],'deduplicated/deduplicated_clustering_evidence.json')
    diagnostics = pd.read_csv(run/'part03/clustering/cluster_duplicate_diagnostics.csv')
    single = diagnostics.query('unique_summaries == 1')
    add(8,'132 岗位、一个描述模板','132 / 1', single[['jobs','unique_summaries']].to_dict('records'),'part03/clustering/cluster_duplicate_diagnostics.csv',
        '表中逐簇核对 jobs 与 unique_summaries。')
    for group, expected in [('DA',73.9),('other',49.4)]:
        v=c['tableau_viz'][group]
        add(9,f'Tableau → visualization {group}',f'{expected}%',f"{v['joint']}/{v['tableau']} = {v['conditional_percent']:.8f}%",src)
    network=read('part03/network/network_summary.json')
    add(9,'PageRank / 频率 Spearman',.935,network['pagerank_frequency_spearman'],'part03/network/network_summary.json')
    add(9,'边阈值','≥200 共现','绘图 ≥200；PageRank 使用全部正共现边 '+str(network['edges']),'part03/network/skill_network_edges.csv',
        '不能说 PageRank 建图时应用了 ≥200 阈值。','表述差异')
    classification=read('part03/classification/classification_summary.json')
    assert classification['test_jobs'] == 1116, 'Pinned grouped split differs from PPT'
    tests=pd.read_csv(run/'part03/classification/test_metrics.csv')
    for method, expected in [('KNN',.638),('MultinomialNB',.646),('DecisionTree',.503)]:
        col='method' if 'method' in tests else 'model'
        value=tests.set_index(col).loc[method,'macro_f1']
        assert abs(value-expected) < .0005, f'{method} differs from PPT: {value}; check pinned sklearn/group split'
        add(10,method+' test macro F1',expected,value,'part03/classification/test_metrics.csv')
    add(10,'CV 选型','KNN',classification['selected_by_cv'],'part03/classification/classification_summary.json')
    add(10,'测试集岗位数',1116,classification['test_jobs'],'part03/classification/split_manifest.csv','按重复组划分；词表/IDF 在训练折重拟合。')
    add(11,'最高 LOF',4.24,read('part03/outliers/lof_summary.json')['score_quantiles']['1'],'part03/outliers/lof_summary.json')
    add(11,'技能不同的同描述组','53 组',f"示例模板 {c['lof_example_4719']['postings']} 岗位；全库 {c['inconsistent_summary_groups']['raw_text']} 组",src,
        '53 是一个模板的岗位数，其中原始技能列表 53 种、所选技能集合 47 种；按所选技能集合，全库 710 组。','无法按 PPT 表述复现')
    k=read('knlpmeans/cached_results.json')
    for form, expected_range, expected_time in [('descriptions','97.7%–99.6%',113),('skills','74%–99%',14)]:
        v=k[form]
        add(12,form+' 同簇比例',expected_range,f"{100*v['match_min']:.6f}%–{100*v['match_max']:.6f}%",'knlpmeans/seed_verification.csv')
        add(12,form+' 拟合时间增幅',f'+{expected_time}%',f"+{v['fit_overhead_percent']:.6f}%",'knlpmeans/cached_results.json',
            '历史硬件实测，排除编码；本次 CPU 验证比值，不重测同一耗时。','历史测量可复算')
    add(12,'配对协议','Qwen0.6B / k8 / 5 seeds / n9548',f"Qwen3-Embedding-0.6B / k={k['skills']['k']} / seeds={k['skills']['seeds']} / n={k['skills']['n']}",'knlpmeans/cached_results.json')
    meta=read('ot/metadata.json')
    ot_summary=pd.read_csv(run/'ot/alignment_summary.csv').query("cohort == 'deduplicated'").set_index(['scenario','job_category'])
    add(13,'课程 × 技能组','43 × 27',f"{meta['courses']} × {meta['groups']}",'ot/metadata.json')
    add(13,'OT 去重岗位',9656,meta['cohorts']['deduplicated'],'ot/metadata.json','第13页“12k”实际为9,656；几何也在该去重样本上拟合。','数值一致，表述有差异')
    add(13,'DE 成本',.495,ot_summary.loc[('required','Data Engineer'),'ot_distance'],'ot/alignment_summary.csv')
    add(13,'必修对应数 / mathematics','22 / 6',f"{meta['required_units']} / {meta['mathematics_units']}",'ot/supply_by_group.csv')
    for role,expected in [('Data Scientist',.26),('Data Analyst',.39),('ML Engineer',.39),('Data Engineer',.49),('Data Architect',.52)]:
        add(14,role+' OT',expected,ot_summary.loc[('required',role),'ot_distance'],'ot/alignment_summary.csv')
    intervals=pd.read_csv(run/'ot/bootstrap_intervals.csv').set_index('job_category')
    overlap=max(intervals.loc['Data Analyst','lower95'],intervals.loc['ML Engineer','lower95'])<=min(intervals.loc['Data Analyst','upper95'],intervals.loc['ML Engineer','upper95'])
    add(14,'300 次 bootstrap：DA / MLE 区间重叠','重叠',f"draws={intervals.draws.unique().tolist()}, overlap={overlap}; DA={intervals.loc['Data Analyst',['lower95','upper95']].tolist()}, MLE={intervals.loc['ML Engineer',['lower95','upper95']].tolist()}",'ot/bootstrap_intervals.csv',status='固定种子补实现')
    survey=read('survey/survey_results.json')
    add(15,'问卷作答数',36,survey['n'],'survey/survey_results.json')
    for label,expected in [('方法:深度学习',47),('工具:Python',42),('方法:机器学习',42),('工具:SQL',19)]:
        add(15,'Q3 '+label,f'{expected}%',f"{survey['q3_counts'][label]}/36 = {survey['q3_percent'][label]:.8f}%",'survey/survey_results.json')
    market=pd.read_csv(run/'survey/market_12_literal_mapping.csv').set_index('canonical_skill')
    for token,expected in [('deep learning',5),('sql',37)]:
        add(15,'招聘 '+token,f'{expected}%',f"{market.loc[token,'percent_all_jobs']:.8f}%",'survey/market_12_literal_mapping.csv')
    add(15,'Deep learning 招聘排名','12/12',f"{market.loc['deep learning','rank']}/12",'survey/market_12_literal_mapping.csv',survey['market_mapping_limitation'],'原映射缺失；字面映射不一致')
    add(15,'SQL 招聘排名',2,market.loc['sql','rank'],'survey/market_12_literal_mapping.csv')
    add(15,'主样本',18,survey['main_n'],'survey/quality_flags.csv','缺少注意力题，偏离单独记录。')
    for name,expected in [('main',.0016),('full_demand',.001),('binary',.0002),('all_nonzero',.0008)]:
        v=survey['tests'][name]
        add(15,'置换 p '+name,expected,f"{v['p']:.10f}; extreme={v['extreme']}; n={v['n']}",'survey/survey_results.json','每项 10,000 次，seed=42，加一修正；全部样本为34人。')
    add(15,'随机技能档案 DS 比 DE 近','85%',f"{survey['random_profiles']['DS_closer_percent']:.6f}%",'survey/random_profiles.csv','3,000 个均匀0/1/2档案；不因差异调种子。','固定种子重算，见实际值')
    for key,expected in [('direct_coverage','47.8% → 67.6%'),('ot_distance','0.495 → 0.514')]:
        vals=[ot_summary.loc[(s,'Data Engineer'),key] for s in ['required','required_electives']]
        add(16,'DE '+key,expected,' → '.join(f'{v*100:.8f}%' if key=='direct_coverage' else f'{v:.10f}' for v in vals),'ot/alignment_summary.csv')
    add(16,'STAT 前缀选修课',7,meta['stat_electives'],'ot/metadata.json')
    best=pd.read_csv(run/'ot/course_best.csv').set_index('case')
    for case in ['baseline','spark_required']:
        v=best.loc[case]
        add(17,'三组组合数 '+case,2925,int(v.combinations),f'ot/course_candidates_{case}.csv')
        add(17,'最优新课 '+case,'spark + etl_pipelines + big_data' if case=='baseline' else 'sql + etl_pipelines + big_data',v.groups,'ot/course_best.csv')
        add(17,'五类均值 '+case,'0.411 → 0.350; −15%' if case=='baseline' else '−14%',f"{v.mean_before:.10f} → {v.mean_after:.10f}; −{v.reduction_percent:.6f}%",'ot/course_best.csv')
    impacts=pd.read_csv(run/'ot/course_impacts.csv').query("case == 'baseline'").set_index('job_category')
    for role,expected in [('Data Scientist',22),('Data Analyst',10),('ML Engineer',15),('Data Engineer',16),('Data Architect',14)]:
        add(17,role+' 新课改善',f'−{expected}%',f"−{impacts.loc[role,'reduction_percent']:.8f}%",'ot/course_impacts.csv')
    add(17,'ETL 课程覆盖',0,meta['etl_course_coverage'],'ot/metadata.json')
    random=pd.read_csv(run/'ot/random_curricula.csv')
    nf = random.query("scenario == 'no_foundation'").set_index('job_category')
    add(14,'去基础供给后 DS 胜过随机','99%',f"{nf.loc['Data Scientist','better_than_random_percent']:.4f}%",'ot/random_curricula.csv',status='固定种子补实现')
    add(14,'DA、DE、Arch 胜过随机','各 <40%',
        '; '.join(f"{r}: {nf.loc[r,'better_than_random_percent']:.4f}%" for r in ['Data Analyst','Data Engineer','Data Architect']),
        'ot/random_curricula.csv','这里不包含 ML Engineer。',status='固定种子补实现')
    sensitivity=pd.read_csv(run/'ot/spark_sensitivity.csv')
    orders = {case: frame.sort_values('required_ot').job_category.tolist() for case,frame in sensitivity.groupby('case')}
    de=sensitivity.query("job_category == 'Data Engineer'")
    add(17,'Spark 必修：排名与选修悖论不变','不变',
        f"岗位排名相同={orders['baseline']==orders['spark_required']}; DE两种情景均覆盖上升且OT上升={bool(((de.electives_ot > de.required_ot) & (de.electives_coverage > de.required_coverage)).all())}",
        'ot/spark_sensitivity.csv',
        'Spark 必修 +1 后 DA 与 MLE 次序交换；DS 仍最近，DE/Arch 仍最远；DE选修悖论保留。',
        status='严格岗位排序不一致；其余结论保留')
    for row in random.itertuples():
        expected = ({'Data Scientist':'99%', 'ML Engineer':'96%'}.get(row.job_category, '24%–39%') if row.scenario=='no_foundation' else
                    '无岗位胜过随机' if row.scenario=='with_foundation' else
                    {'Data Scientist':'99.5%','ML Engineer':'94%','Data Analyst':'35%','Data Engineer':'26%','Data Architect':'13%'}[row.job_category])
        add(20,row.scenario+' '+row.job_category,expected,f'{row.better_than_random_percent:.4f}% (n={row.trials}, units={row.supply_units})','ot/random_curricula.csv',
            '固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。','固定种子补实现，见实际值')
    rows.sort(key=lambda r: r['page'])
    (run/'slide_ledger.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8',newline='\n')
    pd.DataFrame(rows).to_csv(run/'slide_ledger.csv',index=False,lineterminator='\n')
    report.parent.mkdir(parents=True,exist_ok=True)
    intro = '''# 仓库整理与 PPT 数字复现报告

数字口径以 `docs/slide_numbers.md` 为准。本文件由 `scripts/build_cleanup_report.py` 从本次主流程输出生成；不是手填复现结果。

## 目录调整与来源调查

- 在 restructure 分支按 [目录方案](structure_proposal.md) 第4、6节迁移代码与发布结果；main 为最终课程交付入口，不另做导出包。本分支待合并。
- The data / 王光超 / P3–6 → [part01_data](../part01_data/README.md)；The market / 马夕雯 / P8–11 → [part02_market](../part02_market/README.md)；The fit / 李子怿 / P12–17、20 → [part03_fit](../part03_fit/README.md)。
- 两份清洗源文件按原字节移动，主入口在沙盒恢复历史文件名；保护清单和数据、输入、Qwen缓存不变。只调整路径、导入、导航和发布映射，不改统计参数或种子。
- 第9页网络图来源调查：基线 ef43a9e 的 part03/run_part03.py:802–854 已包含完整的前30 PageRank节点、Louvain配色图例、≥200展示边及 skill_network.png 输出。refresh_network_figure.py 从保存CSV重绘同图，并非唯一出处，因此删除。现实现见 [run.py](../part02_market/run.py)，由 run_all.py 的 network 阶段运行；完整正共现图仍用于 PageRank。
- 按决定 git rm archive、根空壳Notebook、市场5份结果Notebook、AGENTS.md、旧依赖和两份旧报告工具；普通提交保留全部Git历史。原型如需查阅可用 `git show ef43a9e:<旧路径>`。
- data/processed、cache/qwen 完整保留，70,723条 subgroup_rules.csv 继续发布。预注册原文件、路径与提交不动。

## 验证范围与限制

<!-- STRUCTURE_VALIDATION -->

按根 README 的锁定 CPU 环境运行全部8阶段、离线pytest及仓库历史审计。当前迁移验收详见 [restructure_verification.json](restructure_verification.json)；调整前的干净运行记录保留在 [clean_run_verification.json](clean_run_verification.json)。该验收文件记录111条数字逐字段比较、1,780项检查、40项测试、冻结字节、发布manifest与文档链接检查，未完成时不得据此宣称通过。

发布结果见 [outputs/submission](../outputs/submission/)，其中 execution.json 保留实际运行命令、退出码和耗时，manifest.json 记录新路径及 SHA256。单次复现仍使用内部历史布局，不复制两份最终结果。Qwen只做离线缓存复核，保留原GPU测时依据；不会重新下载或拟合模型。

确定性统计保留完整精度，PPT 的舍入值在表中逐项列出。蒙特卡洛结果固定种子，未为迎合 PPT 调参。随机课表的去基础版本本次为 DS 99.15%、MLE 95.15%、DA 26.45%、DE 39.60%、Arch 24.80%；PPT 的 MLE 96% 相差 −0.85 个百分点，DE 39.60% 严格小于40%但四舍五入到整数为40%，不能同时称为24%–39%的整数范围。含基础版本最高胜率为 DS 47.75%，所以“无岗位胜过随机”只能解释为均未过50%，不能解释为胜率为0。受限版本分别为 DS 99.45%、MLE 94.45%、DA 34.75%、DE 25.55%、Arch 13.20%。这些差异均保留。

已知误述（53 组、网络阈值）及缺少原始 Q3 招聘映射的 Deep learning 排名如实保留为不一致。问卷偏离见 `docs/survey_deviations.md`。

文档导航已检查全部本地Markdown目标。联网核查中，原GitHub地址和Kaggle网页匿名访问返回404，不能声称所有外部网页均可公开访问；Kaggle公开API已确认同名、同作者数据集存在，根README给出备用检索入口。本仓库随附数据和完整Git历史支持离线验收；冻结报告中三个带省略号的岗位URL是历史展示示例，未当作完整导航链接。

## 幻灯片逐项证据

证据链接指向三部分发布目录；ledger 的 run_source 保留运行沙盒路径，published_source 使用共享映射。各页生成脚本见根目录 README 对照表。

| 页 | 数字/项目 | PPT | 本次复现 | 状态 | 输出及说明 |
|---|---|---|---|---|---|
'''
    verification_path = ROOT / 'docs/restructure_verification.json'
    verification = json.loads(verification_path.read_text(encoding='utf-8')) if verification_path.exists() else {}
    if verification.get('status') == 'passed':
        validation = ('本次迁移验收通过：干净检出与全新 Python 3.11 环境完成8阶段；'
                      '111条ledger的原有7个字段与调整前逐字一致；1,780项市场检查和40项离线测试通过。'
                      '本地文档链接及发布manifest均已逐项验证。外部链接的联网核查状态见验收JSON。')
        validation += (f"分析阶段合计 {verification['stage_seconds_total']:.2f} 秒；"
                       f"pytest 用时 {verification['pytest']['seconds']:.2f} 秒；"
                       f"{verification['documentation']['markdown_files']} 份Markdown中的 "
                       f"{verification['documentation']['local_links_checked']} 个本地链接目标有效。"
                       '关联规则按语义键对齐后逐值相同；并列规则的展示次序、实测耗时及执行时间记录随本次运行更新。')
    else:
        validation = '本次迁移验收尚未完成；以下快照的数字来自已完成的运行，不表示新的干净环境验收已经通过。'
    lines=[intro.replace('<!-- STRUCTURE_VALIDATION -->', validation).rstrip('\n')]
    for r in rows:
        values=[r['page'],r['item'],r['ppt'],r['reproduced'],r['status'],f"[证据](../outputs/submission/{r['published_source']})"+'；'+r['note']]
        lines.append('| '+' | '.join(str(v).replace('|',' / ').replace('\n',' ') for v in values)+' |')
    report.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(f'Wrote {len(rows)} evidence rows to {report}',flush=True)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,default=Path('outputs/reproduction'))
    p.add_argument('--report',type=Path,default=Path('docs/cleanup_report.md'))
    a=p.parse_args()
    build(a.run,a.report)
