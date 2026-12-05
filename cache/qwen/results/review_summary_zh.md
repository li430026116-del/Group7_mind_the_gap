# 输入形式配对实验：结果与待核查结论

本次真实嵌入数值已完成；人工盲评尚未完成，不能把代理指标写成可读性优势。

当前回答：旧 qwen_k8 在技能清单上没有明确综合优势；新配对实验须以两输入在同一固定 revision 下的结果为依据。是否在长描述上更有价值，必须同时检查相对嵌入 K-means 的质量、稳定性、实际摘要及额外成本。

| 输入/交互 | 去重指标 | 相对嵌入基线 Δ | 95% 配对区间 |
| --- | --- | ---: | --- |
| descriptions | heuristic_ari | 0.003058 | [-0.000600, 0.006714] |
| descriptions | heuristic_nmi | 0.001779 | [-0.000430, 0.004030] |
| descriptions | mean_skill_coverage | 0.001689 | [-0.000473, 0.005134] |
| descriptions | mean_skill_prevalence_difference | 0.000671 | [-0.001213, 0.002390] |
| descriptions | silhouette_embedding_cosine | -0.000197 | [-0.000616, 0.000221] |
| descriptions | silhouette_skill_anchor_cosine | 0.000009 | [-0.000269, 0.000358] |
| descriptions | silhouette_tfidf_cosine | -0.000018 | [-0.000158, 0.000085] |
| descriptions_minus_skills | heuristic_ari | 0.000929 | [-0.015732, 0.013189] |
| descriptions_minus_skills | heuristic_nmi | 0.000860 | [-0.008039, 0.007332] |
| descriptions_minus_skills | mean_skill_coverage | 0.003651 | [-0.000601, 0.008534] |
| descriptions_minus_skills | mean_skill_prevalence_difference | 0.002760 | [-0.000995, 0.007452] |
| descriptions_minus_skills | silhouette_embedding_cosine | 0.002561 | [-0.001139, 0.009301] |
| descriptions_minus_skills | silhouette_skill_anchor_cosine | 0.000583 | [-0.000299, 0.001895] |
| descriptions_minus_skills | silhouette_tfidf_cosine | 0.000556 | [-0.000204, 0.001875] |
| skills | heuristic_ari | 0.002129 | [-0.011589, 0.017110] |
| skills | heuristic_nmi | 0.000919 | [-0.006360, 0.008539] |
| skills | mean_skill_coverage | -0.001962 | [-0.007551, 0.001304] |
| skills | mean_skill_prevalence_difference | -0.002089 | [-0.006686, 0.000416] |
| skills | silhouette_embedding_cosine | -0.002759 | [-0.009456, 0.001151] |
| skills | silhouette_skill_anchor_cosine | -0.000574 | [-0.001865, 0.000149] |
| skills | silhouette_tfidf_cosine | -0.000574 | [-0.001865, 0.000149] |

skills/descriptions 的 delta = k-NLPmeans − baseline；descriptions_minus_skills 是两种 delta 按同种子相减。每个口径、基线、指标报告全部预设种子。2,000 次种子配对 bootstrap，95% 区间仅描述固定样本初始化差异；五种子不支持强总体推断。两输入各自的嵌入/文本 TF-IDF 几何不同，不直接比较原始轮廓值；交互差同样只作描述。skill_anchor 的参考空间跨输入不变。描述含额外职责、公司与标题内容，无法把差异单独归因于长度；技能代理的抽取单元不同，其交互差不构成可读性证据。

## 为什么可能不同

技能档案本身已结构化，选择几个中心档案可能与均值中心相近；描述句子有职责和上下文，可能提供更有区分力的摘要质心。这只是待检验机制。描述也含重复公司/招聘模板，中心句可能选中泛话，且定期摘要后的均值更新可能消除改变。检查 matched_clusters.csv 的来源重合和划分 ARI，并对照 summary_history.json 与 iteration_trace.csv。

## 完成结论的固定顺序

1. 先看去重的两个共同评价空间与跨输入 skill_anchor；重点是相对 embedding_kmeans，而非只赢过 TF-IDF。
2. 看同种子差值方向、种子与组抽样稳定性，再检查 full 的重复敏感性；不要把多个相关配对当独立复现。
3. 两人独立完成 blind_review.csv，结合成员原文检查简洁、代表性与区分性；随后解盲并记录分歧。
4. 结合逐文本截断、模板句、簇大小和计算成本解释。仅一个空间改善或指标冲突时写清取舍；若质量和阅读均无可靠改善，明确写“两种输入均未显示 k-NLPmeans 的额外价值”。
5. 只有描述上的数值与人工阅读证据一致更好，才写“在本次描述适配上更有价值”；说明它同时改变了信息内容与摘要单元，不能证明纯粹的文本长度因果效应。

旧 qwen_k8 的 revision 缺失，不能视作同模型版本的严格配对；原结果只作历史背景。新运行未选择最佳种子、未调 k、未据结果改句子过滤。原始描述中的职位名回声使标签指标具有额外偏差。

复现：protocol.json、run_metadata.json、cohorts.csv、sampling.csv、artifact_manifest.json；每种输入的 artifacts/ 保留文档/句子/摘要向量、文本、词表与 TF-IDF，仅本地保存，不提交缓存。
