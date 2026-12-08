本项目分析12,217条 LinkedIn 数据岗位技能，并用聚类、最优传输和36份匿名问卷研究市场需求与课程覆盖。

| PPT 部分 | 文件夹 | 负责人 |
|---|---|---|
| 01 The data · P3–6 | [part01_data](part01_data/README.md) | 王光超 |
| 02 The market · P8–11 | [part02_market](part02_market/README.md) | 马夕雯 |
| 03 The fit · P12–17、20 | [part03_fit](part03_fit/README.md) | 李子怿 |

```powershell
.venv-reproduce/Scripts/python.exe scripts/reproduce.py
```

## 安装与完整验证

课程交付以 main 本身为准，不另做导出包；restructure 分支完成验收后合并。数字清单见 [slide_numbers.md](docs/slide_numbers.md)，全部111条与已知差异见 [cleanup_report.md](docs/cleanup_report.md)。

CPU 主流程用 Python **3.11.9** 验证，建议 Python 3.11。内存建议 8 GB 以上；输出沙盒会复制原始数据和生成中间结果。无需 GPU、Hugging Face 登录或模型下载。所有命令在仓库根目录执行。

Windows PowerShell：

```powershell
python -m venv .venv-reproduce
.venv-reproduce/Scripts/python.exe -m pip install -r requirements.txt -c requirements-lock.txt
.venv-reproduce/Scripts/python.exe scripts/reproduce.py
.venv-reproduce/Scripts/python.exe -m pytest -q | Tee-Object -FilePath outputs/reproduction/pytest.txt
.venv-reproduce/Scripts/python.exe scripts/verify_repository.py
.venv-reproduce/Scripts/python.exe scripts/publish_results.py --run outputs/reproduction
.venv-reproduce/Scripts/python.exe scripts/verify_structure.py --run outputs/reproduction --pytest-log outputs/reproduction/pytest.txt
.venv-reproduce/Scripts/python.exe scripts/build_cleanup_report.py --run outputs/reproduction
```

macOS/Linux 使用相同 Python 版本建立环境，将上述解释器改为 `.venv-reproduce/bin/python`。Windows 是本次实际验证平台；跨平台耗时和浮点末位可能不同。

PowerShell 的 `Tee-Object` 保存测试证据；macOS/Linux 使用 `tee outputs/reproduction/pytest.txt`。结构验收脚本逐项比较调整前111条ledger、8份关键结果表、冻结输入和149项发布哈希，并检查全部本地Markdown链接；报告保存在 [restructure_verification.json](docs/restructure_verification.json)。最后一步只刷新报告与原有ledger，不重跑统计。外部参考链接的联网访问结果另列在验收记录中，不作为离线分析的运行依赖。

`requirements.txt` 固定直接依赖，`requirements-lock.txt` 记录本次干净环境的全部依赖。主流程输出默认到 `outputs/reproduction/`，拒绝覆盖已有运行。再次完整验证时使用 `--output outputs/reproduction_fresh`；仅从失败处继续使用 `--resume`。主流程没有隐式模型下载。

`scikit-learn==1.8.0` 必须保留：1.7.2 的 StratifiedGroupKFold 会得到不同测试岗位集合（930而非1,116），使分类数字变化。本次发现后按原审计版本固定1.8.0，未调整模型参数。关联规则改用等值的密集布尔输入及规则项集缓存以降低运行耗时；数据矩阵本身不变，最终频繁项集和规则与历史结果逐项比较。

执行顺序：Part02 从 raw 副本重建 → Part03 六个模块及独立审计 → 基础数字复算 → 去重聚类 → OT 和补充实验 → 问卷 → Qwen 缓存复算 → 自动生成逐页报告。各阶段的退出码、运行时间、命令和完整日志在 `outputs/reproduction/logs/`，`*.complete` 表示该阶段成功。主流程执行期间不要修改输入或代码；修改后用新的输出目录重新验证。

## 数据与出处

| 数据 | 获取方式及口径 | 保护方式 |
|---|---|---|
| `data/raw/{job_postings,job_skills,job_summary}.csv` | 已随仓库提供的 Kaggle 导出，按唯一 job_link 对齐，共12,217条；来源见参考文献 | 不改写。`docs/data_manifest.json` 固定逻辑字节哈希（CSV 将 CRLF 规范为 LF） |
| `data/processed/` | Part02 已冻结结果；生成脚本为 `part01_data/prepare.py`、`part01_data/standardize.py` | 主流程在输出沙盒重建后逐字段、逐矩阵核对，不覆盖本目录 |
| `data/curriculum/` | BNBU 2026 cohort 四年培养方案人工整理；43门课程 × 27组，逐格依据见 curriculum_map_evidence.csv | 只读；Spark 敏感性仅调整内存供给 |
| `inputs/survey_first36.csv` | 本地问卷 xlsx 的前36份作答；Excel第2–37行（第1行为表头） | 字段白名单脱敏：去掉原ID、IP、来源、来源详情、提交时间。仅保留分析所需问卷项目与用时 |
| `cache/qwen/` | 原 Qwen3-Embedding-0.6B 配对实验的真实结果、文档向量、行号与校验清单 | 无损分片；CPU 校验全部 manifest 哈希，重算匹配和轮廓；不提交模型权重 |

原问卷 xlsx 不提交，默认复现直接使用脱敏 CSV。拥有原文件的组员可重新导出并核对：

```powershell
.venv-reproduce/Scripts/python.exe -m part03_fit.survey.sanitize "数据技能自评与市场认知_36.xlsx" --output inputs/survey_first36.csv
```

读取器使用 `nrows=36`，绝不读取第37份及以后。不得使用任何92行合成问卷；`scripts/verify_repository.py` 检查 Git 对象（包括不可达对象）中的问卷 CSV 及索引中的原问卷/临时导出。审计范围、数量见 `docs/repository_verification.json`。当前各分支历史未发现需要重写的合成问卷，因此不用破坏历史来清除不存在的文件。

原始问卷预注册为 [survey_prediction_preregistration.md](docs/survey_prediction_preregistration.md)，提交 `e8f5618b2e47e6a3db0e03d98636e569a1f63aba` 保持不变并保留为 main 的祖先。实际发放问卷缺少一个注意力检查项目，偏离单列在 [survey_deviations.md](docs/survey_deviations.md)，不回填原预注册。

## 分部分运行

下列命令均为一键主流程的子步骤。Part03 依赖先运行 Part02，问卷依赖 OT，报告依赖全部分析。`--resume` 跳过已有成功标记；首次也可用同一参数。

```powershell
.venv-reproduce/Scripts/python.exe scripts/reproduce.py --stages part02 --resume
.venv-reproduce/Scripts/python.exe scripts/reproduce.py --stages part03 --resume
.venv-reproduce/Scripts/python.exe scripts/reproduce.py --stages core deduplicated --resume
.venv-reproduce/Scripts/python.exe scripts/reproduce.py --stages ot --resume
.venv-reproduce/Scripts/python.exe scripts/reproduce.py --stages survey --resume
.venv-reproduce/Scripts/python.exe scripts/reproduce.py --stages knlpmeans --resume
.venv-reproduce/Scripts/python.exe scripts/reproduce.py --stages report --resume
```

Part02 原脚本要求输出目录不存在或明确允许覆盖，因此入口会先复制脚本和 raw 到 `outputs/reproduction/workspace/`，只对该副本使用覆盖参数；不要直接对仓库根运行带覆盖参数的 Part02 脚本。Git 在 Windows 上可能转换 CRLF；副本按历史哈希转换 LF，原始 `data/` 字节保持不变。完成重建比较后，Part03 使用历史哈希一致的冻结输入副本，避免旧审计把版本信息差异误当成数据变化。只更新了 Part03 完整性清单中的两个已修改脚本哈希，数据哈希未放宽。

Qwen 的 CPU 缓存步骤重算 5 种子、k=8、9,548 去重岗位的匈牙利同簇比例及共同样本的轮廓，+14%/+113% 为原 GPU 运行的 `fit_seconds` 比值；不声称在 CPU 上重新测得相同耗时，也不声称缓存复核等于重新拟合 k-NLPmeans。

如果确需重跑编码和拟合，使用独立的 GPU 环境。原环境版本在 `requirements-embedding.txt` 和缓存 `run_metadata.json`，模型 revision 已冻结。该路径需要下载模型，耗时显著更长；本次没有重新下载/执行 GPU 路径：

```powershell
python -m venv .venv-embedding
.venv-embedding/Scripts/python.exe -m pip install -r requirements-embedding.txt
.venv-embedding/Scripts/python.exe -m part03_fit.knlpmeans.run --experiment input-form --backend sentence-transformers --device cuda --output outputs/bonus/knlpmeans/qwen_regenerated
```

原实验 Python 为3.12.10；完整历史依赖由原运行记录提供。重新生成后比较簇分配和指标，不以墙钟时间作为严格相等的标准。`--backend hash` 只适合离线 smoke 测试，不能替代 PPT 的 Qwen 结果。

## 课程技术点与文件

| 技术点 | 实现 | 可检查的设计 |
|---|---|---|
| 数据整合、清洗、长尾词表 | `part01_data/prepare.py`, `part01_data/standardize.py` | 一对一合并、福利排除、人工指定别名、≥50岗位阈值、二值与TF-IDF |
| K-means、层次聚类、余弦轮廓与稳定性 | `part02_market/run.py` 的 clustering；`part02_market/clustering_deduplicated.py` | k=4–8；固定5种子；全量与去重分开 |
| 频繁项集与关联规则 | `part02_market/run.py` 的 association | 支持度、置信度、lift，分组条件概率 |
| PageRank、HITS、Louvain | `part02_market/run.py` 的 network | 正共现加权图；展示图单独过滤≥200 |
| KNN、Multinomial NB、Decision Tree | `part02_market/run.py` 的 classification | 重复模板分组切分；内层CV；训练折内词表和IDF，避免泄漏 |
| LOF与数据质量复核 | `part02_market/run.py` 的 outliers；`scripts/audit_core.py` | 密度异常不等于坏数据，单模板与模板组数量分开 |
| 抽取式摘要质心 | `part03_fit/knlpmeans/{algorithm,text_inputs,paired}.py` | 同一嵌入、120轮、每20轮摘要更新、末轮数值均值；无生成式LLM |
| PPMI、SVD、平衡最优传输 | `part03_fit/ot_alignment/analysis.py` | 去重共现、64维、27组、POT精确EMD |
| Monte Carlo、bootstrap、组合优化 | `part03_fit/ot_alignment/slide_analysis.py` | 2,000随机课表、每类300重抽、2,925组合全搜索 |
| 预注册置换检验、稳健性、描述统计 | `part03_fit/survey/run.py` | 每人分数集合固定、10,000置换、单侧加一p、独立bootstrap |

## 幻灯片页码 → 脚本 → 输出文件

输出均相对于 `outputs/reproduction/`；逐项完整精度在 `slide_ledger.csv/json` 和 `docs/cleanup_report.md`。本次成功运行的可审阅快照发布在 `outputs/submission/`，发布时按 PPT 映射为01_data、02_market、03_fit；执行记录为 `execution.json`，文件哈希为 `manifest.json`。该快照由 `python scripts/publish_results.py --run outputs/reproduction` 从成功运行发布，不参与计算输入。ledger同时保留 run_source 与 published_source，两者使用同一发布映射。

| 页 | 脚本（除注明外由 reproduce.py 调度） | 输出 |
|---|---|---|
| 3–6 | `scripts/audit_core.py`；Part02两脚本 | `core/core_evidence.json`；`workspace/data/processed/` |
| 8 | `part02_market/run.py`；`part02_market/clustering_deduplicated.py` | `part03/clustering/k_summary.csv`, `cluster_duplicate_diagnostics.csv`；`deduplicated/deduplicated_kmeans_summary.csv` |
| 9 | `part02_market/run.py`；`scripts/audit_core.py` | `part03/association/`；`part03/network/network_summary.json`；`core/core_evidence.json` |
| 10 | `part02_market/run.py` | `part03/classification/test_metrics.csv`, `classification_summary.json`, `split_manifest.csv` |
| 11 | `part02_market/run.py`；`scripts/audit_core.py` | `part03/outliers/lof_summary.json`；`core/core_evidence.json` |
| 12 | `part03_fit/knlpmeans/paired.py`（原编码/拟合）；`cached.py`（CPU复核） | `knlpmeans/seed_verification.csv`, `cached_results.json`；原始证据在 `cache/qwen/results/` |
| 13 | `part03_fit/ot_alignment/analysis.py`, `slide_analysis.py` | `ot/alignment_summary.csv`, `group_distance_matrix.csv`, `supply_by_group.csv`, `metadata.json` |
| 14、20 | `part03_fit/ot_alignment/slide_analysis.py` | `ot/bootstrap_intervals.csv`, `bootstrap_draws.csv`, `random_curricula.csv`, `random_curricula_draws.csv` |
| 15 | `-m part03_fit.survey.sanitize`；`part03_fit/survey/run.py` | `survey/survey_results.json`, `quality_flags.csv`, `*_permutations.csv`, `*_bootstrap.csv`, `market_12_literal_mapping.csv`, `random_profiles.csv` |
| 16 | `part03_fit/ot_alignment/analysis.py`, `slide_analysis.py` | `ot/alignment_summary.csv`, `metadata.json` |
| 17 | `part03_fit/ot_alignment/slide_analysis.py` | `ot/course_candidates_baseline.csv`, `course_candidates_spark_required.csv`, `course_best.csv`, `course_impacts.csv`, `spark_sensitivity.csv` |

页7、18、19无数字清单中的独立定量结论；不为其捏造统计出处。

| PPT 部分 | 已发布结果（无需先运行） |
|---|---|
| The data | [01_data/core](outputs/submission/01_data/core/)；[数据报告](part01_data/README.md) |
| The market | [02_market](outputs/submission/02_market/)（含去重聚类）；P9、11共享[核心证据](outputs/submission/01_data/core/core_evidence.json) |
| The fit | [03_fit](outputs/submission/03_fit/)；[原始Qwen缓存](cache/qwen/) |

## 已知表述差异和统计口径

- k-NLPmeans 是对原论文的抽取式改编，不调用生成式大模型。技能输入抽取最接近簇均值的完整技能档案拼接；描述输入抽取原文句子，并非用LLM生成摘要，也不准确等同于“拼高频词”。
- 第8页0.0319来自12,069个非零**全量**岗位；按描述去重后9,548岗位得到0.0264，作为主分析敏感性补充。
- OT 先按原矩阵行去重、排缺失技能后为9,656行（可包含非缺失但719词表全零的岗位）；聚类先排所有零向量再去重为9,548行。两者不是数据丢失，也不能把第13页“12k”当作实际OT样本量。
- 第3页84%是 `search_country=United States`；第4页539与9,136是标签出现条目，不是不同标签种类；27%含重复组首条，实际去重删除比例约20.92%。
- 第6页未分类6,635包含6,596未匹配和39多重匹配；职位分类为规则代理标签，不是真实职业标注。
- 第9页≥200共现仅过滤展示图，PageRank使用全部正共现边。第11页“53组”实际是同一描述模板下53个岗位；全库原始技能字符串不一致的模板组为721。
- 第15页Q3是“猜市场最常见三项”，不是自评技能。深度学习5%和SQL37%可复算；“深度学习在12项排最后”缺少原始统计选项映射，字面 `statistical analysis` 映射下深度学习第11，不能宣称完全吻合。
- 问卷缺少预注册的指定选项题，主样本18依赖三个可观测标记；主p及三项稳健性均报告完整精度与检验名称。
- 随机课表每份对应独立均匀分配。主敏感性去掉供给中的数学、统计后仍允许随机落入27组；受限版本才禁止落入这两组。全部22份对应版本的“无岗位胜过随机”不能当作字面零胜率，实际比例见报告。每情景独立重置seed=42，所有小幅差异原样报告。
- 新课全集为27组选3，不限原零覆盖组。Spark必修敏感性给必修Spark供给+1，全部选修情景已有Spark，不重复增加。该口径下最优新课与改善幅度可复现，但DA与MLE的严格顺序交换，因此“岗位排名不变”不能完全复现；DS仍最近，DE/Arch仍最远，DE选修悖论保留。选修覆盖率是技能组需求提及份额，并非就业达标率；平衡OT衡量相对结构，所以覆盖提高时距离仍可能上升。

旧实验、Notebook、旧局部依赖与报告工具已从当前树删除；原文件可通过 `git show ef43a9e:<旧路径>` 查阅，Git 历史完整保留。

## 参考文献

1. Kaggle. *LinkedIn Data Science Job Postings & Skills (2024)*. [数据集](https://www.kaggle.com/datasets/asaniczka/data-science-job-postings-and-skills)；[官方API检索](https://www.kaggle.com/api/v1/datasets/list?search=data%20science%20job%20postings%20skills)可核对同名同作者数据集。核查时网页匿名访问返回404，API能确认数据集存在。本项目随附CSV为实际使用版本，以哈希为准，不能拿后续更新覆盖。
2. Diaz-Rodriguez, J. (2026). *Summaries as centroids for interpretable and scalable text clustering*. ICLR 2026. [arXiv:2502.09667](https://arxiv.org/abs/2502.09667)。本实现为抽取式简化，详见上述口径。
3. Flamary, R., et al. (2021). POT: Python Optimal Transport. *JMLR*, 22(78), 1–8. [论文](https://jmlr.org/papers/v22/20-451.html)。
4. Qwen Team. [Qwen3-Embedding-0.6B 模型卡](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B)，本实验 revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`。
5. BNBU. *Four-Year Study Plan of Data Science Programme, 2026 cohort*. 本仓库课程映射与逐格证据位于 `data/curriculum/`。
6. Pedregosa, F., et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR*, 12, 2825–2830. [论文](https://jmlr.org/papers/v12/pedregosa11a.html)。Part03其他算法出处见 `part02_market/references/SOURCES.md`。
