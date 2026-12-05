# 岗位聚类比较：skills

以下为无监督描述性结果。启发式类别并非真值；摘要可读性仍需人工复核。

分母及数据过滤见 metrics.md。种子列表：[0, 1, 2, 3, 4]。均值和样本标准差跨种子计算；CI 为 2,000 次配对种子 bootstrap 的 95% 区间，仅刻画同一固定数据集上的初始化不确定性，少量种子区间不稳定，不代表岗位总体的抽样推断。六项指标均越大越好，但覆盖率高不等于摘要易读。

| 口径 | 方法 | 指标 | 均值 | 标准差 |
| --- | --- | --- | --- | --- |
| deduplicated | embedding_kmeans | silhouette_embedding_cosine | 0.1030 | 0.0095 |
| deduplicated | embedding_kmeans | silhouette_tfidf_cosine | 0.0201 | 0.0018 |
| deduplicated | embedding_kmeans | heuristic_ari | 0.2787 | 0.0214 |
| deduplicated | embedding_kmeans | heuristic_nmi | 0.3079 | 0.0126 |
| deduplicated | embedding_kmeans | mean_skill_coverage | 0.4668 | 0.0128 |
| deduplicated | embedding_kmeans | mean_skill_prevalence_difference | 0.1394 | 0.0029 |
| deduplicated | knlpmeans | silhouette_embedding_cosine | 0.1003 | 0.0055 |
| deduplicated | knlpmeans | silhouette_tfidf_cosine | 0.0195 | 0.0011 |
| deduplicated | knlpmeans | heuristic_ari | 0.2809 | 0.0271 |
| deduplicated | knlpmeans | heuristic_nmi | 0.3088 | 0.0182 |
| deduplicated | knlpmeans | mean_skill_coverage | 0.4648 | 0.0177 |
| deduplicated | knlpmeans | mean_skill_prevalence_difference | 0.1373 | 0.0078 |
| deduplicated | tfidf_kmeans | silhouette_embedding_cosine | 0.0175 | 0.0094 |
| deduplicated | tfidf_kmeans | silhouette_tfidf_cosine | 0.0248 | 0.0028 |
| deduplicated | tfidf_kmeans | heuristic_ari | 0.2385 | 0.0094 |
| deduplicated | tfidf_kmeans | heuristic_nmi | 0.3092 | 0.0033 |
| deduplicated | tfidf_kmeans | mean_skill_coverage | 0.5101 | 0.0213 |
| deduplicated | tfidf_kmeans | mean_skill_prevalence_difference | 0.1823 | 0.0047 |
| full | embedding_kmeans | silhouette_embedding_cosine | 0.1163 | 0.0238 |
| full | embedding_kmeans | silhouette_tfidf_cosine | 0.0264 | 0.0039 |
| full | embedding_kmeans | heuristic_ari | 0.3541 | 0.0116 |
| full | embedding_kmeans | heuristic_nmi | 0.3667 | 0.0201 |
| full | embedding_kmeans | mean_skill_coverage | 0.4521 | 0.0129 |
| full | embedding_kmeans | mean_skill_prevalence_difference | 0.1459 | 0.0056 |
| full | knlpmeans | silhouette_embedding_cosine | 0.1076 | 0.0199 |
| full | knlpmeans | silhouette_tfidf_cosine | 0.0245 | 0.0024 |
| full | knlpmeans | heuristic_ari | 0.3382 | 0.0117 |
| full | knlpmeans | heuristic_nmi | 0.3637 | 0.0249 |
| full | knlpmeans | mean_skill_coverage | 0.4581 | 0.0162 |
| full | knlpmeans | mean_skill_prevalence_difference | 0.1489 | 0.0043 |
| full | tfidf_kmeans | silhouette_embedding_cosine | -0.0090 | 0.0099 |
| full | tfidf_kmeans | silhouette_tfidf_cosine | 0.0320 | 0.0025 |
| full | tfidf_kmeans | heuristic_ari | 0.2781 | 0.0328 |
| full | tfidf_kmeans | heuristic_nmi | 0.3628 | 0.0265 |
| full | tfidf_kmeans | mean_skill_coverage | 0.5633 | 0.0239 |
| full | tfidf_kmeans | mean_skill_prevalence_difference | 0.2323 | 0.0244 |

## 稳定性

成对稳定性数值相关，因此仅报均值/标准差，不把所有配对当作独立样本计算置信区间。

| 口径 | 方法 | 扰动 | 配对数 | 平均 ARI | 标准差 |
| --- | --- | --- | --- | --- | --- |
| deduplicated | embedding_kmeans | group_subsample | 10 | 0.5707 | 0.1053 |
| deduplicated | embedding_kmeans | seed | 10 | 0.6873 | 0.0663 |
| deduplicated | knlpmeans | group_subsample | 10 | 0.6307 | 0.1631 |
| deduplicated | knlpmeans | seed | 10 | 0.6496 | 0.0756 |
| deduplicated | tfidf_kmeans | group_subsample | 10 | 0.5428 | 0.0694 |
| deduplicated | tfidf_kmeans | seed | 10 | 0.5681 | 0.1132 |
| full | embedding_kmeans | group_subsample | 10 | 0.7521 | 0.0917 |
| full | embedding_kmeans | seed | 10 | 0.7154 | 0.1617 |
| full | knlpmeans | group_subsample | 10 | 0.7665 | 0.0876 |
| full | knlpmeans | seed | 10 | 0.6769 | 0.1702 |
| full | tfidf_kmeans | group_subsample | 10 | 0.6262 | 0.0840 |
| full | tfidf_kmeans | seed | 10 | 0.6696 | 0.1337 |

解释方式：先看去重口径的两种共同空间轮廓系数、配对差值，再看两类稳定性；全量口径用于检查重复岗位影响。
摘要覆盖度/区分度仅为解释性代理指标。建议隐去方法名，按随机顺序请两位组员对各簇摘要的可读性、代表性和区分性分别打 1–5 分，并记录两人分歧。
若各指标相互冲突，应报告取舍，不宣称全面提升。不能用启发式标签挑选 k 或最佳种子。
