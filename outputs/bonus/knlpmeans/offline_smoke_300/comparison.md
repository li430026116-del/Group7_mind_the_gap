# 岗位技能聚类比较

此运行使用哈希后端或小样本，只验证流程，不能据此宣称 k-NLPmeans 优于 K-means。

分母及数据过滤见 metrics.md。种子列表：[0, 1, 2, 3, 4]。均值和样本标准差跨种子计算；CI 为 2,000 次配对种子 bootstrap 的 95% 区间，仅刻画同一固定数据集上的初始化不确定性，少量种子区间不稳定，不代表岗位总体的抽样推断。六项指标均越大越好，但覆盖率高不等于摘要易读。

| 口径 | 方法 | 指标 | 均值 | 标准差 |
| --- | --- | --- | --- | --- |
| deduplicated | embedding_kmeans | silhouette_embedding_cosine | 0.1538 | 0.0176 |
| deduplicated | embedding_kmeans | silhouette_tfidf_cosine | 0.0112 | 0.0016 |
| deduplicated | embedding_kmeans | heuristic_ari | 0.1090 | 0.0317 |
| deduplicated | embedding_kmeans | heuristic_nmi | 0.2400 | 0.0412 |
| deduplicated | embedding_kmeans | mean_skill_coverage | 0.4611 | 0.0339 |
| deduplicated | embedding_kmeans | mean_skill_prevalence_difference | 0.1396 | 0.0141 |
| deduplicated | knlpmeans | silhouette_embedding_cosine | 0.1649 | 0.0130 |
| deduplicated | knlpmeans | silhouette_tfidf_cosine | 0.0128 | 0.0043 |
| deduplicated | knlpmeans | heuristic_ari | 0.1099 | 0.0243 |
| deduplicated | knlpmeans | heuristic_nmi | 0.2566 | 0.0435 |
| deduplicated | knlpmeans | mean_skill_coverage | 0.4850 | 0.0184 |
| deduplicated | knlpmeans | mean_skill_prevalence_difference | 0.1658 | 0.0194 |
| deduplicated | tfidf_kmeans | silhouette_embedding_cosine | -0.0268 | 0.0167 |
| deduplicated | tfidf_kmeans | silhouette_tfidf_cosine | 0.0229 | 0.0032 |
| deduplicated | tfidf_kmeans | heuristic_ari | 0.1872 | 0.0610 |
| deduplicated | tfidf_kmeans | heuristic_nmi | 0.2652 | 0.0592 |
| deduplicated | tfidf_kmeans | mean_skill_coverage | 0.5215 | 0.0259 |
| deduplicated | tfidf_kmeans | mean_skill_prevalence_difference | 0.1420 | 0.0204 |
| full | embedding_kmeans | silhouette_embedding_cosine | 0.1445 | 0.0623 |
| full | embedding_kmeans | silhouette_tfidf_cosine | 0.0170 | 0.0047 |
| full | embedding_kmeans | heuristic_ari | 0.1438 | 0.0542 |
| full | embedding_kmeans | heuristic_nmi | 0.2668 | 0.0325 |
| full | embedding_kmeans | mean_skill_coverage | 0.4898 | 0.0609 |
| full | embedding_kmeans | mean_skill_prevalence_difference | 0.1719 | 0.0673 |
| full | knlpmeans | silhouette_embedding_cosine | 0.1390 | 0.0558 |
| full | knlpmeans | silhouette_tfidf_cosine | 0.0172 | 0.0042 |
| full | knlpmeans | heuristic_ari | 0.1472 | 0.0609 |
| full | knlpmeans | heuristic_nmi | 0.2805 | 0.0313 |
| full | knlpmeans | mean_skill_coverage | 0.4850 | 0.0745 |
| full | knlpmeans | mean_skill_prevalence_difference | 0.1810 | 0.0521 |
| full | tfidf_kmeans | silhouette_embedding_cosine | -0.0248 | 0.0203 |
| full | tfidf_kmeans | silhouette_tfidf_cosine | 0.0225 | 0.0039 |
| full | tfidf_kmeans | heuristic_ari | 0.1649 | 0.0622 |
| full | tfidf_kmeans | heuristic_nmi | 0.2544 | 0.0711 |
| full | tfidf_kmeans | mean_skill_coverage | 0.5190 | 0.0215 |
| full | tfidf_kmeans | mean_skill_prevalence_difference | 0.1344 | 0.0057 |

## 稳定性

成对稳定性数值相关，因此仅报均值/标准差，不把所有配对当作独立样本计算置信区间。

| 口径 | 方法 | 扰动 | 配对数 | 平均 ARI | 标准差 |
| --- | --- | --- | --- | --- | --- |
| deduplicated | embedding_kmeans | group_subsample | 10 | 0.6262 | 0.0705 |
| deduplicated | embedding_kmeans | seed | 10 | 0.6611 | 0.0657 |
| deduplicated | knlpmeans | group_subsample | 10 | 0.7752 | 0.0719 |
| deduplicated | knlpmeans | seed | 10 | 0.7492 | 0.0804 |
| deduplicated | tfidf_kmeans | group_subsample | 10 | 0.1960 | 0.0738 |
| deduplicated | tfidf_kmeans | seed | 10 | 0.2316 | 0.0524 |
| full | embedding_kmeans | group_subsample | 10 | 0.5596 | 0.0767 |
| full | embedding_kmeans | seed | 10 | 0.6691 | 0.1314 |
| full | knlpmeans | group_subsample | 10 | 0.6756 | 0.1206 |
| full | knlpmeans | seed | 10 | 0.6789 | 0.1282 |
| full | tfidf_kmeans | group_subsample | 10 | 0.1571 | 0.0726 |
| full | tfidf_kmeans | seed | 10 | 0.2073 | 0.0787 |

解释方式：先看去重口径的两种共同空间轮廓系数、配对差值，再看两类稳定性；全量口径用于检查重复岗位影响。
摘要覆盖度/区分度仅为解释性代理指标。建议隐去方法名，按随机顺序请两位组员对各簇摘要的可读性、代表性和区分性分别打 1–5 分，并记录两人分歧。
若各指标相互冲突，应报告取舍，不宣称全面提升。不能用启发式标签挑选 k 或最佳种子。
