# 仓库整理与 PPT 数字复现报告

数字口径以 `docs/slide_numbers.md` 为准。本文件由 `scripts/build_cleanup_report.py` 从本次主流程输出生成；不是手填复现结果。

## 本次修改

- 在本地 main 以 merge 整合 OT 与 Qwen 配对实验，保留原预注册提交与文件。
- 提升独立审计代码为正式脚本；补齐 2,000 次随机课表、每类 300 次 bootstrap、全部 C(27,3)=2,925 组合、问卷预注册主/稳健性/次要分析。
- 问卷只发布前 36 份的字段白名单 CSV，移除原 ID、IP、来源和提交时间；原始 xlsx 与旧审计临时文件不提交。
- 提供约 142 MB 的 Qwen 结果/文档向量缓存；CPU 验证哈希、匹配和轮廓，无模型下载。
- 新建独立虚拟环境与相对路径主流程。Part02 仅去掉机器专属解释器限制；复制原始数据到输出沙盒重建，逐字段/矩阵核对，再为 Part03 提供历史哈希一致的输入副本；原 data/ 不写入。
- 旧结果、旧原型、PR 工作记录移至 archive 并注明不参与主流程；固定随机种子与依赖版本。

## 验证范围与限制

干净环境使用 Python 3.11.9 和固定依赖，从不含本地忽略文件的 Git 索引导出副本执行 README 主流程。全部 8 个阶段成功；Part03 的 1,780 项技术检查通过。详细历史结果比对与原始数据字节检查见 `docs/clean_run_verification.json`。可审阅输出发布到 `outputs/submission/`，其中 `execution.json` 记录每步退出码和耗时，`manifest.json` 记录结果哈希；该快照不参与计算输入。

运行记录见输出目录 `logs/*.json` 和 `logs/*.log`；数据重建比对见 `part02_verification.json`。Qwen 部分使用真实 GPU 运行的缓存，未把缓存验证声称为重新训练；+14%/+113% 是原硬件测量，不能保证新硬件相同耗时。

确定性统计保留完整精度，PPT 的舍入值在表中逐项列出。蒙特卡洛结果固定种子，未为迎合 PPT 调参。随机课表的去基础版本本次为 DS 99.15%、MLE 95.15%、DA 26.45%、DE 39.60%、Arch 24.80%；PPT 的 MLE 96% 相差 −0.85 个百分点，DE 39.60% 严格小于40%但四舍五入到整数为40%，不能同时称为24%–39%的整数范围。含基础版本最高胜率为 DS 47.75%，所以“无岗位胜过随机”只能解释为均未过50%，不能解释为胜率为0。受限版本分别为 DS 99.45%、MLE 94.45%、DA 34.75%、DE 25.55%、Arch 13.20%。这些差异均保留。

已知误述（53 组、网络阈值）及缺少原始 Q3 招聘映射的 Deep learning 排名如实保留为不一致。问卷偏离见 `docs/survey_deviations.md`。

## 幻灯片逐项证据

输出路径相对于本次运行目录。各页生成脚本见根目录 README 对照表。

| 页 | 数字/项目 | PPT | 本次复现 | 状态 | 输出及说明 |
|---|---|---|---|---|---|

| 3 | 岗位数 | 12217 | 12217 | 一致（按显示精度） | core/core_evidence.json； |
| 3 | 日期 first_seen | 2024-01-12 至 01-17 | 2024-01-12 至 2024-01-17 | 一致（按显示精度） | core/core_evidence.json； |
| 3 | 美国比例 | 84% | 84.23508226% | 数值一致，表述有差异 | core/core_evidence.json；search_country 是搜索条件元数据，不等于核实过的岗位地理位置。 |
| 3 | mid-senior | 89% | 89.37546042% | 一致（按显示精度） | core/core_evidence.json； |
| 4 | 删除福利标签条目 | 539 | 539 | 一致（按显示精度） | core/core_evidence.json； |
| 4 | 标记待审条目 | 9136 | 9136 | 一致（按显示精度） | core/core_evidence.json； |
| 4 | 同一描述最多出现 | 136 | 136 | 一致（按显示精度） | core/core_evidence.json； |
| 4 | 重复描述岗位比例 | 27% | 26.82327904% | 一致（按显示精度） | core/core_evidence.json；包含重复组首条；去重实际删除 2,556/12,217=20.92%。 |
| 5 | 原始规范化标签 | 64957 | 64957 | 一致（按显示精度） | core/core_evidence.json； |
| 5 | 仅出现一次 | 46174 | 46174 | 一致（按显示精度） | core/core_evidence.json； |
| 5 | 岗位阈值 | 50 | 50 | 一致（按显示精度） | core/core_evidence.json； |
| 5 | 技能列数 | 719 | 719 | 一致（按显示精度） | core/core_evidence.json； |
| 5 | 单例比例 | 71% | 71.08394784% | 一致（按显示精度） | core/core_evidence.json； |
| 5 | 矩阵非零比例 | 1.9% | 1.88291857% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | python | 39% | 4755/12217 = 38.92117541% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | sql | 37% | 4520/12217 = 36.99762626% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | communication | 34% | 4175/12217 = 34.17369240% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | data analysis | 26% | 3227/12217 = 26.41401326% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | machine learning | 22% | 2632/12217 = 21.54375051% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | data visualization | 19% | 2267/12217 = 18.55611034% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | project management | 14% | 1715/12217 = 14.03781616% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | aws | 14% | 1714/12217 = 14.02963084% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | data engineering | 14% | 1698/12217 = 13.89866579% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | tableau | 14% | 1671/12217 = 13.67766227% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | Communication 秩 | 5 → 3 | 5 → 3 | 一致（按显示精度） | core/core_evidence.json； |
| 6 | 匹配至少一条职位规则 | 46% | 46.00965867% | 一致（按显示精度） | core/core_evidence.json； |
| 6 | Data Analyst | 1883 | 1883 | 一致（按显示精度） | core/core_evidence.json； |
| 6 | Data Engineer | 1715 | 1715 | 一致（按显示精度） | core/core_evidence.json； |
| 6 | ML Engineer | 818 | 818 | 一致（按显示精度） | core/core_evidence.json； |
| 6 | Data Scientist | 798 | 798 | 一致（按显示精度） | core/core_evidence.json； |
| 6 | Data Architect | 368 | 368 | 一致（按显示精度） | core/core_evidence.json； |
| 6 | 未单一分类 | 6635 | 6635 | 数值一致，表述有差异 | core/core_evidence.json；unclassified=6,596，ambiguous=39；PPT 的 6,635 是两者合计。 |
| 8 | k 范围 | 4–8 | 4–8 | 一致（按显示精度） | part03/clustering/k_summary.csv； |
| 8 | 全量最佳平均余弦轮廓 | 0.0319 | 0.0318780752640786 | 一致（按显示精度） | part03/clustering/k_summary.csv；12,069 个非零岗位；每次轮廓抽样 2,000。 |
| 8 | 轮廓抽样数 | 2000 | 2000 | 一致（按显示精度） | part03/clustering/evaluation_sample.csv； |
| 8 | 去重最佳平均余弦轮廓 | 0.0264 | 0.026384144678485082 | 一致（按显示精度） | deduplicated/deduplicated_clustering_evidence.json； |
| 8 | 132 岗位、一个描述模板 | 132 / 1 | [{'jobs': 132, 'unique_summaries': 1}] | 一致（按显示精度） | part03/clustering/cluster_duplicate_diagnostics.csv；表中逐簇核对 jobs 与 unique_summaries。 |
| 9 | Tableau → visualization DA | 73.9% | 539/729 = 73.93689986% | 一致（按显示精度） | core/core_evidence.json； |
| 9 | Tableau → visualization other | 49.4% | 465/942 = 49.36305732% | 一致（按显示精度） | core/core_evidence.json； |
| 9 | PageRank / 频率 Spearman | 0.935 | 0.9347527391794315 | 一致（按显示精度） | part03/network/network_summary.json； |
| 9 | 边阈值 | ≥200 共现 | 绘图 ≥200；PageRank 使用全部正共现边 133890 | 表述差异 | part03/network/skill_network_edges.csv；不能说 PageRank 建图时应用了 ≥200 阈值。 |
| 10 | KNN test macro F1 | 0.638 | 0.6380498873289226 | 一致（按显示精度） | part03/classification/test_metrics.csv； |
| 10 | MultinomialNB test macro F1 | 0.646 | 0.6456625130902373 | 一致（按显示精度） | part03/classification/test_metrics.csv； |
| 10 | DecisionTree test macro F1 | 0.503 | 0.5025728931119566 | 一致（按显示精度） | part03/classification/test_metrics.csv； |
| 10 | CV 选型 | KNN | KNN | 一致（按显示精度） | part03/classification/classification_summary.json； |
| 10 | 测试集岗位数 | 1116 | 1116 | 一致（按显示精度） | part03/classification/split_manifest.csv；按重复组划分；词表/IDF 在训练折重拟合。 |
| 11 | 最高 LOF | 4.24 | 4.236670008018686 | 一致（按显示精度） | part03/outliers/lof_summary.json； |
| 11 | 技能不同的同描述组 | 53 组 | 示例模板 53 岗位；全库 721 组 | 无法按 PPT 表述复现 | core/core_evidence.json；53 是一个模板的岗位数，其中原始技能列表 53 种、所选技能集合 47 种；按所选技能集合，全库 710 组。 |
| 12 | descriptions 同簇比例 | 97.7%–99.6% | 97.706326%–99.612484% | 一致（按显示精度） | knlpmeans/seed_verification.csv； |
| 12 | descriptions 拟合时间增幅 | +113% | +112.646049% | 历史测量可复算 | knlpmeans/cached_results.json；历史硬件实测，排除编码；本次 CPU 验证比值，不重测同一耗时。 |
| 12 | skills 同簇比例 | 74%–99% | 74.371596%–99.444910% | 一致（按显示精度） | knlpmeans/seed_verification.csv； |
| 12 | skills 拟合时间增幅 | +14% | +13.935084% | 历史测量可复算 | knlpmeans/cached_results.json；历史硬件实测，排除编码；本次 CPU 验证比值，不重测同一耗时。 |
| 12 | 配对协议 | Qwen0.6B / k8 / 5 seeds / n9548 | Qwen3-Embedding-0.6B / k=8 / seeds=[0, 1, 2, 3, 4] / n=9548 | 一致（按显示精度） | knlpmeans/cached_results.json； |
| 13 | 课程 × 技能组 | 43 × 27 | 43 × 27 | 一致（按显示精度） | ot/metadata.json； |
| 13 | OT 去重岗位 | 9656 | 9656 | 数值一致，表述有差异 | ot/metadata.json；第13页“12k”实际为9,656；几何也在该去重样本上拟合。 |
| 13 | DE 成本 | 0.495 | 0.4947450203892664 | 一致（按显示精度） | ot/alignment_summary.csv； |
| 13 | 必修对应数 / mathematics | 22 / 6 | 22 / 6 | 一致（按显示精度） | ot/supply_by_group.csv； |
| 14 | Data Scientist OT | 0.26 | 0.2555006623555432 | 一致（按显示精度） | ot/alignment_summary.csv； |
| 14 | Data Analyst OT | 0.39 | 0.3912532353153277 | 一致（按显示精度） | ot/alignment_summary.csv； |
| 14 | ML Engineer OT | 0.39 | 0.3938443833261298 | 一致（按显示精度） | ot/alignment_summary.csv； |
| 14 | Data Engineer OT | 0.49 | 0.4947450203892664 | 一致（按显示精度） | ot/alignment_summary.csv； |
| 14 | Data Architect OT | 0.52 | 0.5197150688928768 | 一致（按显示精度） | ot/alignment_summary.csv； |
| 14 | 300 次 bootstrap：DA / MLE 区间重叠 | 重叠 | draws=[300], overlap=True; DA=[0.3851598385877171, 0.3983218337119655], MLE=[0.3823765158560847, 0.4066633858601738] | 固定种子补实现 | ot/bootstrap_intervals.csv； |
| 14 | 去基础供给后 DS 胜过随机 | 99% | 99.1500% | 固定种子补实现 | ot/random_curricula.csv； |
| 14 | DA、DE、Arch 胜过随机 | 各 <40% | Data Analyst: 26.4500%; Data Engineer: 39.6000%; Data Architect: 24.8000% | 固定种子补实现 | ot/random_curricula.csv；这里不包含 ML Engineer。 |
| 15 | 问卷作答数 | 36 | 36 | 一致（按显示精度） | survey/survey_results.json； |
| 15 | Q3 方法:深度学习 | 47% | 17/36 = 47.22222222% | 一致（按显示精度） | survey/survey_results.json； |
| 15 | Q3 工具:Python | 42% | 15/36 = 41.66666667% | 一致（按显示精度） | survey/survey_results.json； |
| 15 | Q3 方法:机器学习 | 42% | 15/36 = 41.66666667% | 一致（按显示精度） | survey/survey_results.json； |
| 15 | Q3 工具:SQL | 19% | 7/36 = 19.44444444% | 一致（按显示精度） | survey/survey_results.json； |
| 15 | 招聘 deep learning | 5% | 4.94393100% | 一致（按显示精度） | survey/market_12_literal_mapping.csv； |
| 15 | 招聘 sql | 37% | 36.99762600% | 一致（按显示精度） | survey/market_12_literal_mapping.csv； |
| 15 | Deep learning 招聘排名 | 12/12 | 11/12 | 原映射缺失；字面映射不一致 | survey/market_12_literal_mapping.csv；No original Q3-to-market mapping found. Literal statistical analysis has 594 jobs, below deep learning 604; DL is 11/12, not last. Do not tune mapping to PPT. |
| 15 | SQL 招聘排名 | 2 | 2 | 一致（按显示精度） | survey/market_12_literal_mapping.csv； |
| 15 | 主样本 | 18 | 18 | 一致（按显示精度） | survey/quality_flags.csv；缺少注意力题，偏离单独记录。 |
| 15 | 置换 p main | 0.0016 | 0.0015998400; extreme=15; n=18 | 一致（按显示精度） | survey/survey_results.json；每项 10,000 次，seed=42，加一修正；全部样本为34人。 |
| 15 | 置换 p full_demand | 0.001 | 0.0010998900; extreme=10; n=18 | 一致（按显示精度） | survey/survey_results.json；每项 10,000 次，seed=42，加一修正；全部样本为34人。 |
| 15 | 置换 p binary | 0.0002 | 0.0001999800; extreme=1; n=18 | 一致（按显示精度） | survey/survey_results.json；每项 10,000 次，seed=42，加一修正；全部样本为34人。 |
| 15 | 置换 p all_nonzero | 0.0008 | 0.0007999200; extreme=7; n=34 | 一致（按显示精度） | survey/survey_results.json；每项 10,000 次，seed=42，加一修正；全部样本为34人。 |
| 15 | 随机技能档案 DS 比 DE 近 | 85% | 83.700000% | 固定种子重算，见实际值 | survey/random_profiles.csv；3,000 个均匀0/1/2档案；不因差异调种子。 |
| 16 | DE direct_coverage | 47.8% → 67.6% | 47.76813781% → 67.62228090% | 一致（按显示精度） | ot/alignment_summary.csv； |
| 16 | DE ot_distance | 0.495 → 0.514 | 0.4947450204 → 0.5139938286 | 一致（按显示精度） | ot/alignment_summary.csv； |
| 16 | STAT 前缀选修课 | 7 | 7 | 一致（按显示精度） | ot/metadata.json； |
| 17 | 三组组合数 baseline | 2925 | 2925 | 一致（按显示精度） | ot/course_candidates_baseline.csv； |
| 17 | 最优新课 baseline | spark + etl_pipelines + big_data | spark / etl_pipelines / big_data | 一致（按显示精度） | ot/course_best.csv； |
| 17 | 五类均值 baseline | 0.411 → 0.350; −15% | 0.4110116741 → 0.3495352750; −14.957336% | 一致（按显示精度） | ot/course_best.csv； |
| 17 | 三组组合数 spark_required | 2925 | 2925 | 一致（按显示精度） | ot/course_candidates_spark_required.csv； |
| 17 | 最优新课 spark_required | sql + etl_pipelines + big_data | sql / etl_pipelines / big_data | 一致（按显示精度） | ot/course_best.csv； |
| 17 | 五类均值 spark_required | −14% | 0.3885121380 → 0.3346988720; −13.851116% | 一致（按显示精度） | ot/course_best.csv； |
| 17 | Data Scientist 新课改善 | −22% | −21.77469407% | 一致（按显示精度） | ot/course_impacts.csv； |
| 17 | Data Analyst 新课改善 | −10% | −10.12295946% | 一致（按显示精度） | ot/course_impacts.csv； |
| 17 | ML Engineer 新课改善 | −15% | −14.68107692% | 一致（按显示精度） | ot/course_impacts.csv； |
| 17 | Data Engineer 新课改善 | −16% | −15.99935282% | 一致（按显示精度） | ot/course_impacts.csv； |
| 17 | Data Architect 新课改善 | −14% | −14.46263684% | 一致（按显示精度） | ot/course_impacts.csv； |
| 17 | ETL 课程覆盖 | 0 | 0 | 一致（按显示精度） | ot/metadata.json； |
| 17 | Spark 必修：排名与选修悖论不变 | 不变 | 岗位排名相同=False; DE两种情景均覆盖上升且OT上升=True | 严格岗位排序不一致；其余结论保留 | ot/spark_sensitivity.csv；Spark 必修 +1 后 DA 与 MLE 次序交换；DS 仍最近，DE/Arch 仍最远；DE选修悖论保留。 |
| 20 | no_foundation Data Analyst | 24%–39% | 26.4500% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | no_foundation Data Scientist | 99% | 99.1500% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | no_foundation Data Engineer | 24%–39% | 39.6000% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | no_foundation ML Engineer | 96% | 95.1500% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | no_foundation Data Architect | 24%–39% | 24.8000% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | with_foundation Data Analyst | 无岗位胜过随机 | 11.7500% (n=2000, units=22) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | with_foundation Data Scientist | 无岗位胜过随机 | 47.7500% (n=2000, units=22) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | with_foundation Data Engineer | 无岗位胜过随机 | 0.5000% (n=2000, units=22) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | with_foundation ML Engineer | 无岗位胜过随机 | 31.4000% (n=2000, units=22) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | with_foundation Data Architect | 无岗位胜过随机 | 0.0500% (n=2000, units=22) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | restricted_random Data Analyst | 35% | 34.7500% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | restricted_random Data Scientist | 99.5% | 99.4500% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | restricted_random Data Engineer | 26% | 25.5500% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | restricted_random ML Engineer | 94% | 94.4500% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
| 20 | restricted_random Data Architect | 13% | 13.2000% (n=2000, units=14) | 固定种子补实现，见实际值 | ot/random_curricula.csv；固定 seed=42；每种情景重置 RNG；14页复用 no_foundation 结果。 |
