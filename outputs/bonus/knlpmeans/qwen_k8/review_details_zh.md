**Qwen k=8 审阅附件：逐簇阅读与核验记录｜2026-11-23**

结论见 [中文总结](review_summary_zh.md)。只读取 qwen_k8 的实验产物，并使用其对应的 Part 02 数据核对来源、岗位标题和既定评价口径；没有引入其他实验结果。

**逐段阅读范围与标准**

读完 cluster_summaries.md 固定展示的 seed=0 全部 48 段，未按效果挑种子；另阅读 TF-IDF 全量 seed=1 的 94 人小簇。其余种子只做来源与结构核验，没有冒称全部 240 段都进行了定性阅读。评语由助手阅读原文后写下，不是两位独立人类评审的盲评。

“主题明确”仅表示技术人员可以认出技能方向，不表示自然语言流畅；所有方法均把五条 Skills 档案拼接为段落。岗位标题和 classified 类别只用于事后核验，不作为聚类特征，也不当作职业真值。簇编号只在所在运行内有意义。

**deduplicated / tfidf_kmeans / seed=0**

| 簇 | 人数 | 可读性、区分性及岗位对应的阅读记录 |
| --- | ---: | --- |
| C0 | 284 | 数据录入：data entry/Office/accuracy 清楚，职位名 Data Entry Specialist/Clerk 相符；较容易区分。 |
| C1 | 1,016 | 数据工程：AWS/Spark/Hadoop/Kafka 技术组合明确，工程师职位相符；五条长清单重复。 |
| C2 | 1,170 | 架构与治理：data architecture/governance/privacy 明确，但夹杂分析及工程，职业边界较宽。 |
| C3 | 336 | 医学检验：medical technology/chemistry/hematology 明确，岗位标题相符；不属于核心数据职业。 |
| C4 | 1,511 | 数据分析/BI：Tableau/Power BI/统计分析明确，Analyst 标题相符；与治理簇仍有重叠。 |
| C5 | 2,616 | 泛 SQL/IT：从四项技能到很长清单混在一起；工程、DBA、安全职位混合，摘要难以对应单一职业。 |
| C6 | 1,633 | 泛业务分析：软技能、项目管理与 Office 较多；主题宽泛，与 C5 及分析簇区分不足。 |
| C7 | 982 | 数据科学/ML：深度学习、NLP、PyTorch 明确，Scientist/ML Engineer 标题相符；较好辨认。 |

**deduplicated / embedding_kmeans / seed=0**

| 簇 | 人数 | 可读性、区分性及岗位对应的阅读记录 |
| --- | ---: | --- |
| C0 | 1,823 | 数据治理/分析：质量、清洗、可视化明确，但缺少专属技术组合，与 C5 分界偏弱。 |
| C1 | 970 | 云端数据工程：AWS/Spark/Hadoop/Kafka 明确，工程标题相符；与 C2 技能重叠较多。 |
| C2 | 1,354 | 工程与平台/治理：工具更广，包含建模、治理及 BI；与 C1 都是工程岗位，难当独立职业类别。 |
| C3 | 369 | 医学检验：技能与 Medical Laboratory 标题相符，易区分；仅 1/369 人 classified，标签指标不能评估该主题。 |
| C4 | 1,038 | 数据科学/ML：深度学习、NLP、MLOps 主题清楚，对应 Scientist/ML Engineer；与传统分析相比可区分。 |
| C5 | 1,680 | 数据分析/BI：Tableau/Power BI/统计检验清楚，对应 Analyst；长且重复，与 C0 仍有重叠。 |
| C6 | 1,425 | 泛技能：communication/project management/troubleshooting 不能说明职业；常见标题含数据中心技术员，代表性弱。 |
| C7 | 889 | SQL/数据库：database management/design、Oracle、PL/SQL 支持 DBA 主题；夹杂宽泛分析/管理要求。 |

**deduplicated / knlpmeans / seed=0**

| 簇 | 人数 | 可读性、区分性及岗位对应的阅读记录 |
| --- | ---: | --- |
| C0 | 1,825 | 治理/分析：与嵌入基线 C0 的摘要完全相同；Analyst/Governance 方向可辨，职业边界宽。 |
| C1 | 920 | 云端数据工程：与嵌入基线 C1 为同一组五条档案，仅次序不同；主题明确但未增加解释信息。 |
| C2 | 1,366 | 工程与平台/治理：与嵌入基线 C2 为同一组档案；与 C1 都偏数据工程，分界不直观。 |
| C3 | 368 | 医学检验：与嵌入基线 C3 的摘要完全相同；368 人、仅 1 人 classified，能揭示非目标岗位。 |
| C4 | 1,059 | 数据科学/ML：与嵌入基线 C4 为同一组档案；PyTorch/NLP/MLOps 与相应职位相符。 |
| C5 | 1,668 | 数据分析/BI：与嵌入基线 C5 为同一组档案；主题明确，但并未更精练，仍与 C0 重叠。 |
| C6 | 1,427 | 泛技能：与嵌入基线 C6 为同一组档案；1,427 人难由 communication/project management 概括职业。 |
| C7 | 915 | SQL/数据库：替换了一条来源，新增很长的泛治理档案；DBA 主题仍可辨，没有明显改善区分性。 |

**full / tfidf_kmeans / seed=0**

| 簇 | 人数 | 可读性、区分性及岗位对应的阅读记录 |
| --- | ---: | --- |
| C0 | 718 | 医学检验与录入混合：quality control/data entry/medical technology 同时出现，岗位标题确实混合，类型不纯。 |
| C1 | 331 | 模板化数据工程：技术清单高度重复，331/331 人 classified 为 Data Engineer；主题清楚但重复频数影响明显。 |
| C2 | 3,813 | 泛分析/项目管理：3,813 人的大簇，标题从 Analyst 到 DBA、数据中心不等；摘要不能提供窄职业定义。 |
| C3 | 590 | IT 安全/DLP：后几条可见 DLP/cybersecurity/virtualization，与常见安全职位相符；第一条较泛，需通读才识别。 |
| C4 | 2,025 | 数据分析与科学混合：Tableau、R、统计/机器学习共现，Analyst/Scientist 两类标题混合；区分度中等。 |
| C5 | 964 | ML/MLOps：PyTorch、部署、容器、MLOps 清楚，与工程标题吻合；仍是重复长清单。 |
| C6 | 1,484 | 治理/数据架构：governance/privacy/catalog 等明确，对应架构与工程；与分析/工程簇边界仍宽。 |
| C7 | 2,144 | 数据工程：Spark/Airflow/云平台明确，工程标题吻合；与 C1 区别更像模板/工具组合而非独立职业。 |

**full / embedding_kmeans / seed=0**

| 簇 | 人数 | 可读性、区分性及岗位对应的阅读记录 |
| --- | ---: | --- |
| C0 | 1,065 | 数据中心/基础设施：摘要很短，以 data center 为主；常见标题还包括 DLP 安全工程，代表性不足。 |
| C1 | 2,367 | 数据工程：云平台/Spark/仓储清楚，工程师标题相符；覆盖多类技术栈，文字重复。 |
| C2 | 1,424 | SQL/治理/数据库：DBA、架构、分析共同出现；摘要宽泛但有数据库方向，职业区分不充分。 |
| C3 | 1,336 | 泛管理/软技能：communication/project management 重复；AML、合规、数据中心等职位混合，无法命名成窄职业。 |
| C4 | 466 | 医学检验：medical technology/hematology/ASCP 与标题吻合；466 人、0 人 classified，标签评估完全遗漏。 |
| C5 | 1,349 | ML/MLOps：PyTorch、NLP、模型部署清楚，与 ML Engineer/Scientist 相符；可区分但不精练。 |
| C6 | 2,170 | 分析/BI/部分科学：Python/SQL/Tableau/统计与标题吻合；与 SQL/治理簇有明显重叠。 |
| C7 | 1,892 | 治理/分析：质量、清洗、报告等通用数据工作，主要为 Analyst；与 C6 分界不够清晰。 |

**full / knlpmeans / seed=0**

| 簇 | 人数 | 可读性、区分性及岗位对应的阅读记录 |
| --- | ---: | --- |
| C0 | 1,113 | 数据中心/基础设施：与嵌入基线 C0 摘要完全相同，仍未覆盖常见 DLP 安全职位，代表性不足。 |
| C1 | 2,397 | 数据工程：AWS/Spark/Hadoop/仓储清楚，工程标题相符；摘要来源略变，未见可读性改善。 |
| C2 | 1,599 | SQL/BI/治理：比嵌入基线更偏分析，Analyst 标题增加；与 C6/C7 区分仍不清晰。 |
| C3 | 1,345 | 泛管理/软技能：AML、合规、数据中心等职位混杂；新增来源继续堆积通用要求，不能说明统一职业。 |
| C4 | 465 | 医学检验：与嵌入基线 C4 摘要完全相同；465 人、0 人 classified，非核心数据职业主题。 |
| C5 | 1,325 | ML/MLOps：深度学习、NLP、部署与相应职位相符；主题明确，源档案改动没有明显改善流畅度。 |
| C6 | 1,942 | 分析/BI/科学：更多统计建模与预测，Analyst/Scientist 混合；与 C2/C7 重叠。 |
| C7 | 1,883 | 治理/分析：与嵌入基线 C7 摘要完全相同，主题宽泛；未出现独特的解释优势。 |

**额外异常检查**

TF-IDF 全量 seed=1 / C2 的 94 人簇：五条摘要均出现云安全、CISM/CISSP/CISA、DLP 等技能，来源与簇成员一致。职位名为 Manager, Data Loss Prevention (DLP) Engineer (Symantec) 48 人、Principal Associate, Data Loss Prevention (DLP) Engineer 46 人，共 32 个 summary_group_id。该簇覆盖率 0.90760、区分度代理 0.68708；高分部分反映重复模板/窄主题。它不是空簇或数值异常，也不能仅凭高分判定整个方法解释性最佳。

**完整性与独立复算**

| 项目 | 核验结果 |
| --- | --- |
| 主运行 | 2 口径 × 3 方法 × 5 种子 = 30；参数 k=8、120 次更新一致 |
| 岗位分配 | 324,255 条；每个运行无重复 row_index，与同口径应纳入岗位完全一致 |
| 最终摘要 | 240 段；每段 5 个不同档案，来源均在最终簇，文本逐字可追溯 |
| 迭代与历史 | 3,600 条主运行 trace；400 条历史摘要，10 次 k-NLPmeans × 5 次摘要 × 8 簇 |
| 摘要调度 | 20/40/60/80/100；第 120 轮为均值更新；历史文本与原档案拼接一致 |
| 稳定性 | 120 对 = 2 口径 × 3 方法 × 2 扰动 × 10 对；交集人数与重复组抽样吻合 |
| 数值 | 所有 CSV 数值有限，无缺失；8 个非空簇、无空簇修复；均值更新 SSE 未异常上升 |
| 已复算 | 全部 30 个 TF-IDF 轮廓系数、标签 ARI/NMI；240 簇解释性代理；60 对种子 ARI/NMI；36 行汇总与 24 行配对区间 |
| 初始化一致性 | 同种子两嵌入方法在首次摘要前的 19 轮 SSE 与 changed_rows 一致 |
| 无法独立复算 | 未保存真实嵌入及抽样逐岗位分配：不能独立复算 Qwen 轮廓系数、中心抽取排序或 60 对组抽样 ARI/NMI |
| 历史成员归属 | 历史文本已核对来源；未保存中间标签，未声称独立验证每轮历史来源的簇归属 |
| 版本留存 | 输入 SHA-256 与 manifest 均核对；模型 revision/resolved_revision 为空，运行时源码提交未写入 metadata |

**未收敛的五次主运行**

| 口径 | 方法 | 种子 | 第 120 轮仍改变的岗位数 |
| --- | --- | ---: | ---: |
| deduplicated | knlpmeans | 3 | 3 |
| deduplicated | knlpmeans | 4 | 3 |
| full | knlpmeans | 0 | 2 |
| full | knlpmeans | 3 | 2 |
| full | knlpmeans | 4 | 2 |

这是固定迭代预算下的结果；不追加迭代、不改写本次实验，也不把它误称为代码修复。没有证据表明现有指标由代码错误造成。

**配对区间敏感性：k-NLPmeans − 嵌入 K-means**

原报告的 bootstrap 区间已按原随机种子 42、2,000 次重采样复算。另枚举全部 5^5=3,125 个有放回种子样本，结论方向基本一致，区间差异不是 Monte Carlo 次数不足造成。下列 t 区间为均值差 ± t(0.975,4) × 配对差样本标准差 / √5，依赖近似正态假设；与 bootstrap 的差别说明五种子推断敏感，不能择优挑选区间。所有比较均探索性、未做多重比较校正。

| 口径 | 指标 | 均值差 | bootstrap 95% | 配对 t 95% | 正向种子数 |
| --- | --- | ---: | --- | --- | ---: |
| deduplicated | silhouette_embedding_cosine | -0.00034 | [-0.00203, 0.00087] | [-0.00277, 0.00209] | 3/5 |
| deduplicated | silhouette_tfidf_cosine | -0.00015 | [-0.00040, 0.00006] | [-0.00051, 0.00021] | 1/5 |
| deduplicated | heuristic_ari | -0.00100 | [-0.00525, 0.00263] | [-0.00757, 0.00557] | 2/5 |
| deduplicated | heuristic_nmi | 0.00016 | [-0.00258, 0.00290] | [-0.00439, 0.00470] | 2/5 |
| deduplicated | mean_skill_coverage | -0.00035 | [-0.00376, 0.00396] | [-0.00668, 0.00599] | 2/5 |
| deduplicated | mean_skill_prevalence_difference | 0.00198 | [0.00069, 0.00377] | [-0.00058, 0.00455] | 5/5 |
| full | silhouette_embedding_cosine | -0.00551 | [-0.01139, -0.00015] | [-0.01456, 0.00354] | 1/5 |
| full | silhouette_tfidf_cosine | -0.00124 | [-0.00252, -0.00012] | [-0.00317, 0.00068] | 1/5 |
| full | heuristic_ari | -0.00863 | [-0.01581, -0.00164] | [-0.02032, 0.00306] | 1/5 |
| full | heuristic_nmi | -0.00249 | [-0.00448, -0.00034] | [-0.00595, 0.00098] | 2/5 |
| full | mean_skill_coverage | 0.00434 | [-0.00647, 0.01352] | [-0.01155, 0.02024] | 4/5 |
| full | mean_skill_prevalence_difference | -0.00015 | [-0.00169, 0.00174] | [-0.00298, 0.00268] | 2/5 |

**稳定性敏感性**

每次删掉一个运行及其相关配对，在剩下四次运行的六对上重算平均差。下面的范围是五次删一运行的敏感性范围，不是置信区间；不把十个共享运行的配对当独立样本。

| 口径 | 扰动 | 基线 | 平均 ARI 差 | 删一运行后范围 |
| --- | --- | --- | ---: | --- |
| deduplicated | seed | embedding_kmeans | 0.00442 | [0.00038, 0.00844] |
| deduplicated | seed | tfidf_kmeans | 0.08205 | [-0.00533, 0.14344] |
| deduplicated | group_subsample | embedding_kmeans | 0.01284 | [-0.00386, 0.02897] |
| deduplicated | group_subsample | tfidf_kmeans | 0.08456 | [0.03114, 0.13777] |
| full | seed | embedding_kmeans | -0.00395 | [-0.03486, 0.01027] |
| full | seed | tfidf_kmeans | 0.00826 | [-0.12458, 0.10360] |
| full | group_subsample | embedding_kmeans | 0.00119 | [-0.00563, 0.00468] |
| full | group_subsample | tfidf_kmeans | 0.01309 | [-0.05615, 0.06768] |

**解释性口径及机制核验**

覆盖率先对岗位计算摘要覆盖其技能的比例，再在簇内平均、簇间等权；区分度为选中技能在簇内减簇外的出现率，按簇内频次加权，再对簇等权。两项均已从 assignments、summaries 及原二值矩阵复算。

“重复技能提及比例”按每段 1 − 去重技能数/总技能提及数计算，再对 40 个去重 k-NLPmeans 摘要平均，为 40.9%；不是不同岗位重复率。空格分词仅是篇幅描述，不是 Qwen tokenizer 的 token 数。

去重摘要更新当轮会改变 17.0%–25.6% 的岗位分配，SSE 升为前一轮的 1.653–1.721 倍；均值步骤随后下降。摘要向量与均值质心的构造及范数不同，不能把这种 SSE 上升本身认定为错误。最终同种子两嵌入方法分配相近，支持“扰动后多数回到相似划分”的解释，但不足以证明具体因果机制。

全量 k-NLPmeans 种子 0、3 最终划分在簇编号置换后完全相同，稳定性 ARI=1 属于相同划分，不是缺失值或编号比较错误；两者仍各有 2 个岗位在末轮变化。

**原始证据文件指纹（SHA-256）**

下列指纹对应本次审查读取的原结果；新增总结与附件不会改写这些文件。输入数据指纹另见 run_metadata.json。

| 文件 | SHA-256 |
| --- | --- |
| run_metadata.json | `83d4e06d3de0de59d57cae20eb86f97713be433123141113de5faf1e19a9f74e` |
| metrics.csv | `29920c01908bd61658f34eaea222178b73294c9be6b471dd74f1002df251ed18` |
| assignments.csv | `6b110fbdfbf8f111e28270727c2cfd3eb340dadc2f74d8021f0c6534eb5be4f7` |
| summaries.csv | `d3f4c2c7722880789965abe234c6546b84bbfd58598083a350f7428379def4ea` |
| stability.csv | `3ea3ab9a3deb06f37d6e08141b0978e88ebb418ae0f5d4fbfc4f021013200637` |
| iteration_trace.csv | `f0cfddaa1d654470224bcb5edd398021b27fcb7a4a57bef09cdf7a446dc6acc3` |
| paired_deltas.csv | `bb48d0c1f447b1d9b7b8e5a60da7f2038485af9f99d8d34ee38022ef8083bc9f` |
