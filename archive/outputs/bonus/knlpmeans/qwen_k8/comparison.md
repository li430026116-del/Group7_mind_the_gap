# 岗位技能聚类比较

以下为无监督描述性结果。启发式类别并非真值；摘要可读性仍需人工复核。

分母及数据过滤见 metrics.md。种子列表：[0, 1, 2, 3, 4]。均值和样本标准差跨种子计算；CI 为 2,000 次配对种子 bootstrap 的 95% 区间，仅刻画同一固定数据集上的初始化不确定性，少量种子区间不稳定，不代表岗位总体的抽样推断。六项指标均越大越好，但覆盖率高不等于摘要易读。

| 口径 | 方法 | 指标 | 均值 | 标准差 |
| --- | --- | --- | --- | --- |
| deduplicated | embedding_kmeans | silhouette_embedding_cosine | 0.0998 | 0.0122 |
| deduplicated | embedding_kmeans | silhouette_tfidf_cosine | 0.0200 | 0.0018 |
| deduplicated | embedding_kmeans | heuristic_ari | 0.2856 | 0.0288 |
| deduplicated | embedding_kmeans | heuristic_nmi | 0.3124 | 0.0166 |
| deduplicated | embedding_kmeans | mean_skill_coverage | 0.4702 | 0.0140 |
| deduplicated | embedding_kmeans | mean_skill_prevalence_difference | 0.1395 | 0.0047 |
| deduplicated | knlpmeans | silhouette_embedding_cosine | 0.0995 | 0.0104 |
| deduplicated | knlpmeans | silhouette_tfidf_cosine | 0.0199 | 0.0017 |
| deduplicated | knlpmeans | heuristic_ari | 0.2846 | 0.0260 |
| deduplicated | knlpmeans | heuristic_nmi | 0.3126 | 0.0159 |
| deduplicated | knlpmeans | mean_skill_coverage | 0.4698 | 0.0164 |
| deduplicated | knlpmeans | mean_skill_prevalence_difference | 0.1415 | 0.0029 |
| deduplicated | tfidf_kmeans | silhouette_embedding_cosine | 0.0173 | 0.0094 |
| deduplicated | tfidf_kmeans | silhouette_tfidf_cosine | 0.0248 | 0.0028 |
| deduplicated | tfidf_kmeans | heuristic_ari | 0.2385 | 0.0094 |
| deduplicated | tfidf_kmeans | heuristic_nmi | 0.3092 | 0.0033 |
| deduplicated | tfidf_kmeans | mean_skill_coverage | 0.5096 | 0.0233 |
| deduplicated | tfidf_kmeans | mean_skill_prevalence_difference | 0.1815 | 0.0048 |
| full | embedding_kmeans | silhouette_embedding_cosine | 0.1116 | 0.0166 |
| full | embedding_kmeans | silhouette_tfidf_cosine | 0.0262 | 0.0029 |
| full | embedding_kmeans | heuristic_ari | 0.3466 | 0.0100 |
| full | embedding_kmeans | heuristic_nmi | 0.3653 | 0.0121 |
| full | embedding_kmeans | mean_skill_coverage | 0.4580 | 0.0179 |
| full | embedding_kmeans | mean_skill_prevalence_difference | 0.1494 | 0.0060 |
| full | knlpmeans | silhouette_embedding_cosine | 0.1061 | 0.0120 |
| full | knlpmeans | silhouette_tfidf_cosine | 0.0250 | 0.0024 |
| full | knlpmeans | heuristic_ari | 0.3380 | 0.0086 |
| full | knlpmeans | heuristic_nmi | 0.3628 | 0.0122 |
| full | knlpmeans | mean_skill_coverage | 0.4623 | 0.0058 |
| full | knlpmeans | mean_skill_prevalence_difference | 0.1493 | 0.0076 |
| full | tfidf_kmeans | silhouette_embedding_cosine | -0.0091 | 0.0099 |
| full | tfidf_kmeans | silhouette_tfidf_cosine | 0.0320 | 0.0025 |
| full | tfidf_kmeans | heuristic_ari | 0.2781 | 0.0328 |
| full | tfidf_kmeans | heuristic_nmi | 0.3628 | 0.0265 |
| full | tfidf_kmeans | mean_skill_coverage | 0.5583 | 0.0232 |
| full | tfidf_kmeans | mean_skill_prevalence_difference | 0.2356 | 0.0239 |

## 稳定性

成对稳定性数值相关，因此仅报均值/标准差，不把所有配对当作独立样本计算置信区间。

| 口径 | 方法 | 扰动 | 配对数 | 平均 ARI | 标准差 |
| --- | --- | --- | --- | --- | --- |
| deduplicated | embedding_kmeans | group_subsample | 10 | 0.6145 | 0.1577 |
| deduplicated | embedding_kmeans | seed | 10 | 0.6457 | 0.0461 |
| deduplicated | knlpmeans | group_subsample | 10 | 0.6273 | 0.1542 |
| deduplicated | knlpmeans | seed | 10 | 0.6501 | 0.0457 |
| deduplicated | tfidf_kmeans | group_subsample | 10 | 0.5428 | 0.0694 |
| deduplicated | tfidf_kmeans | seed | 10 | 0.5681 | 0.1132 |
| full | embedding_kmeans | group_subsample | 10 | 0.6381 | 0.0965 |
| full | embedding_kmeans | seed | 10 | 0.6818 | 0.1173 |
| full | knlpmeans | group_subsample | 10 | 0.6393 | 0.1006 |
| full | knlpmeans | seed | 10 | 0.6779 | 0.1539 |
| full | tfidf_kmeans | group_subsample | 10 | 0.6262 | 0.0840 |
| full | tfidf_kmeans | seed | 10 | 0.6696 | 0.1337 |

解释方式：先看去重口径的两种共同空间轮廓系数、配对差值，再看两类稳定性；全量口径用于检查重复岗位影响。
摘要覆盖度/区分度仅为解释性代理指标。建议隐去方法名，按随机顺序请两位组员对各簇摘要的可读性、代表性和区分性分别打 1–5 分，并记录两人分歧。
若各指标相互冲突，应报告取舍，不宣称全面提升。不能用启发式标签挑选 k 或最佳种子。
