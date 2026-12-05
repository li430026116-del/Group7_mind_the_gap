# 岗位聚类比较：descriptions

以下为无监督描述性结果。启发式类别并非真值；摘要可读性仍需人工复核。

分母及数据过滤见 metrics.md。种子列表：[0, 1, 2, 3, 4]。均值和样本标准差跨种子计算；CI 为 2,000 次配对种子 bootstrap 的 95% 区间，仅刻画同一固定数据集上的初始化不确定性，少量种子区间不稳定，不代表岗位总体的抽样推断。六项指标均越大越好，但覆盖率高不等于摘要易读。

| 口径 | 方法 | 指标 | 均值 | 标准差 |
| --- | --- | --- | --- | --- |
| deduplicated | embedding_kmeans | silhouette_embedding_cosine | 0.0869 | 0.0067 |
| deduplicated | embedding_kmeans | silhouette_tfidf_cosine | 0.0115 | 0.0040 |
| deduplicated | embedding_kmeans | heuristic_ari | 0.5371 | 0.0501 |
| deduplicated | embedding_kmeans | heuristic_nmi | 0.5288 | 0.0458 |
| deduplicated | embedding_kmeans | mean_skill_coverage | 0.1885 | 0.0073 |
| deduplicated | embedding_kmeans | mean_skill_prevalence_difference | 0.1847 | 0.0139 |
| deduplicated | knlpmeans | silhouette_embedding_cosine | 0.0867 | 0.0063 |
| deduplicated | knlpmeans | silhouette_tfidf_cosine | 0.0115 | 0.0040 |
| deduplicated | knlpmeans | heuristic_ari | 0.5402 | 0.0522 |
| deduplicated | knlpmeans | heuristic_nmi | 0.5306 | 0.0474 |
| deduplicated | knlpmeans | mean_skill_coverage | 0.1902 | 0.0103 |
| deduplicated | knlpmeans | mean_skill_prevalence_difference | 0.1854 | 0.0144 |
| deduplicated | tfidf_kmeans | silhouette_embedding_cosine | 0.0242 | 0.0101 |
| deduplicated | tfidf_kmeans | silhouette_tfidf_cosine | 0.0061 | 0.0005 |
| deduplicated | tfidf_kmeans | heuristic_ari | 0.1788 | 0.0554 |
| deduplicated | tfidf_kmeans | heuristic_nmi | 0.2268 | 0.0462 |
| deduplicated | tfidf_kmeans | mean_skill_coverage | 0.1679 | 0.0192 |
| deduplicated | tfidf_kmeans | mean_skill_prevalence_difference | 0.1481 | 0.0197 |
| full | embedding_kmeans | silhouette_embedding_cosine | 0.1083 | 0.0023 |
| full | embedding_kmeans | silhouette_tfidf_cosine | 0.0262 | 0.0032 |
| full | embedding_kmeans | heuristic_ari | 0.5311 | 0.0758 |
| full | embedding_kmeans | heuristic_nmi | 0.5444 | 0.0491 |
| full | embedding_kmeans | mean_skill_coverage | 0.1784 | 0.0200 |
| full | embedding_kmeans | mean_skill_prevalence_difference | 0.1904 | 0.0131 |
| full | knlpmeans | silhouette_embedding_cosine | 0.1086 | 0.0016 |
| full | knlpmeans | silhouette_tfidf_cosine | 0.0263 | 0.0032 |
| full | knlpmeans | heuristic_ari | 0.5469 | 0.0805 |
| full | knlpmeans | heuristic_nmi | 0.5551 | 0.0513 |
| full | knlpmeans | mean_skill_coverage | 0.1748 | 0.0216 |
| full | knlpmeans | mean_skill_prevalence_difference | 0.1925 | 0.0081 |
| full | tfidf_kmeans | silhouette_embedding_cosine | 0.0245 | 0.0160 |
| full | tfidf_kmeans | silhouette_tfidf_cosine | 0.0357 | 0.0034 |
| full | tfidf_kmeans | heuristic_ari | 0.1102 | 0.0420 |
| full | tfidf_kmeans | heuristic_nmi | 0.2116 | 0.0450 |
| full | tfidf_kmeans | mean_skill_coverage | 0.1314 | 0.0107 |
| full | tfidf_kmeans | mean_skill_prevalence_difference | 0.1708 | 0.0394 |

## 稳定性

成对稳定性数值相关，因此仅报均值/标准差，不把所有配对当作独立样本计算置信区间。

| 口径 | 方法 | 扰动 | 配对数 | 平均 ARI | 标准差 |
| --- | --- | --- | --- | --- | --- |
| deduplicated | embedding_kmeans | group_subsample | 10 | 0.7796 | 0.0794 |
| deduplicated | embedding_kmeans | seed | 10 | 0.7745 | 0.0778 |
| deduplicated | knlpmeans | group_subsample | 10 | 0.7858 | 0.0814 |
| deduplicated | knlpmeans | seed | 10 | 0.7808 | 0.0856 |
| deduplicated | tfidf_kmeans | group_subsample | 10 | 0.4931 | 0.1317 |
| deduplicated | tfidf_kmeans | seed | 10 | 0.4340 | 0.1040 |
| full | embedding_kmeans | group_subsample | 10 | 0.6829 | 0.0994 |
| full | embedding_kmeans | seed | 10 | 0.7308 | 0.1673 |
| full | knlpmeans | group_subsample | 10 | 0.7809 | 0.1315 |
| full | knlpmeans | seed | 10 | 0.7598 | 0.1728 |
| full | tfidf_kmeans | group_subsample | 10 | 0.6286 | 0.1739 |
| full | tfidf_kmeans | seed | 10 | 0.6238 | 0.0888 |

解释方式：先看去重口径的两种共同空间轮廓系数、配对差值，再看两类稳定性；全量口径用于检查重复岗位影响。
摘要覆盖度/区分度仅为解释性代理指标。建议隐去方法名，按随机顺序请两位组员对各簇摘要的可读性、代表性和区分性分别打 1–5 分，并记录两人分歧。
若各指标相互冲突，应报告取舍，不宣称全面提升。不能用启发式标签挑选 k 或最佳种子。
