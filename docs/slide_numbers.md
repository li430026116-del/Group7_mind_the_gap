# PPT 数字与口径（最终版 PPT）

代码整理时以本文件为准核对。页码对应最终提交的 PPT。

## 数字清单

- 3：12,217 岗位；2024-01-12 至 01-17；84% 美国；89% mid-senior
- 4：删 539 个福利标签，标记 9,136 个；27% 岗位描述重复；一段描述出现 136 次
- 5：原始标签 64,957；46,174 个只出现一次（71%）；阈值 ≥50 岗位；719 技能；矩阵非零 1.9%
- 6：Python 39%、SQL 37%、Communication 34%、Data analysis 26%、ML 22%、Data viz 19%、PM/AWS/Data engineering/Tableau 各 14%；Communication 合并前第 5、合并后第 3；46% 匹配职位名规则；DA 1,883、DE 1,715、MLE 818、DS 798、Arch 368、未分类 6,635
- 8：k=4–8 最佳平均余弦轮廓 0.0319（全量数据，2,000 岗位抽样；去重后为 0.0264）；132 个岗位同簇且只有 1 段不同描述
- 9：提到 Tableau 的岗位中同时提 data visualization：DA 73.9%，其他 49.4%；PageRank 与频率秩相关 0.935；网络边阈值 ≥200 共现
- 10：测试 macro F1：KNN 0.638、NB 0.646、DT 0.503；KNN 由交叉验证选出；测试集 1,116 岗位，按重复模板分组划分
- 11：最高 LOF 4.24；53 组描述相同但技能列表不同
- 12：k-NLPmeans 与 embedding K-means（同一套 Qwen3-Embedding-0.6B 嵌入，k=8，5 个种子，匈牙利算法匹配簇号）同簇比例：完整描述 97.7%–99.6%，技能列表 74%–99%；拟合耗时 +14%（技能）/ +113%（描述），不含编码；9,548 去重岗位
- 13：43 门课 × 27 技能组；9,656 去重岗位；技能距离由去重岗位的共现计算（PPT 写 12k，实际为 9,656）；DE 运输成本 0.495；必修课 22 个课程-技能组对应，其中 mathematics 6 个
- 14：OT 距离 DS 0.26、DA 0.39、MLE 0.39、DE 0.49、Arch 0.52；DA 与 MLE 的 300 次 bootstrap 区间重叠；去掉数学统计后胜过随机课表 DS 99%，分析师、数据工程师、架构师 <40%
- 15：36 名学生；选入前三 Deep learning 47%、Python 42%、ML 42%；Deep learning 在 12 项中招聘排最后（5%）；SQL 招聘排第二（37%），被 19% 学生选；预注册置换检验主样本 18 人 p=0.0016；稳健性 p=0.001 / 0.0002 / 0.0008；随机技能组合 85% 离 DS 比离 DE 近
- 16：选修加入后 DE 覆盖率 47.8%→67.6%，OT 0.495→0.514；统计选修 7 门
- 17：穷举 2,925 种三技能组新课；最优 spark + etl_pipelines + big_data；五类岗位平均距离 0.411→0.350（−15%）；DS −22%、DA −10%、MLE −15%、DE −16%、Arch −14%；etl_pipelines 无课程覆盖
- 20：随机课表 2,000 次；去掉数学统计后 DS 99%、MLE 96%、其余 24%–39%；含数学统计时无岗位胜过随机

## 四项此前无出处的分析的口径

1. 随机课表（第 14、20 页）：必修课去掉 mathematics 和 statistics 两组后剩 14 个课程-技能组对应。每次把这 14 个对应各自均匀随机分到 27 个技能组，重复 2,000 次，用与主分析相同的成本矩阵和岗位需求算 OT 距离，报告我们的距离小于随机课表的比例。含数学统计时用全部 22 个对应。敏感性分析：随机课表也不能落在这两组时，DS 99.5%、MLE 94%、DA 35%、DE 26%、Arch 13%。
2. Bootstrap（第 14 页）：每类岗位内对岗位有放回重抽样 300 次，重算需求分布和 OT 距离，报告 95% 区间。
3. 穷举新课（第 17 页）：27 个技能组任取 3 个，共 C(27,3)=2,925 种。新课作为必修课，给这三个组各加 1 份供给，目标是五类岗位 OT 距离的平均值。敏感性分析：把 spark 算作必修已教时，岗位排名和选修悖论不变，最优新课为 sql + etl_pipelines + big_data，平均距离缩小 14%。
4. 问卷检验（第 15 页）：按仓库里的 survey_prediction_preregistration.md 执行。只用问卷 xlsx 的前 36 行，第 37 行以后不是真实数据，任何 92 行的问卷 CSV 都是合成数据，不得使用。

## 已知的表述差异（PPT 已提交，不改 PPT，在 README 中说明）

- k-NLPmeans 的摘要是抽取式的（取离簇中心最近岗位的高频技能拼成一句），不调用大语言模型，是对原论文的简化改编。
- 第 8 页轮廓系数 0.0319 为全量数据口径，去重后为 0.0264。
- 第 13 页"12k postings"实际为 9,656 条去重岗位。

## 参考文献

- Kaggle: LinkedIn Data Science Job Postings & Skills (2024)
- Diaz-Rodriguez, J. (2026). Summaries as centroids for interpretable and scalable text clustering. ICLR 2026. arXiv:2502.09667
- Flamary, R. et al. (2021). POT: Python Optimal Transport. JMLR 22(78)
- Qwen3-Embedding-0.6B（Hugging Face 模型卡）
- BNBU Four-Year Study Plan of Data Science Programme (2026 cohort)
