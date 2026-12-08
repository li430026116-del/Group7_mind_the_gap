# 课程提交目录结构提案（只读盘点）

> 实施说明：本文主体保留调整前的只读盘点与提案语态；已由 restructure 按用户决定实施，archive、AGENTS等从当前树删除，不另做导出包。实际验收以 [cleanup_report.md](cleanup_report.md) 为准，导航链接已指向当前实现。

盘点基线：`main`，提交 `ef43a9e`；2026-12-05 至 2026-12-06（Asia/Shanghai）。本次只新增本文件，没有实施移动、删除、改名、依赖更新、重跑分析、Git 暂存或提交。本文的“移动/合并/删除”均为后续建议，不表示已经执行。

推荐采用 **`part01_data/`、`part02_market/`、`part03_fit/` 三个代码入口，并在 `outputs/submission/` 下按 `01_data/`、`02_market/`、`03_fit/` 排列发布结果**。保留当前数据接口、完整 Qwen 缓存及冻结校验材料，先解决教师找代码的问题；大幅裁剪输入应作为独立的、需要重新验证的变更。

## 1. 判断依据与范围

本次读取了根 README、所有正式脚本的路径/导入引用、三份测试、依赖文件、Notebook 单元和已有运行元数据；没有通过执行分析或测试来推断用途，因为这些命令会写结果或缓存。

- 当前计算入口：[scripts/reproduce.py](../scripts/reproduce.py)，依次调度 part02、part03、core、deduplicated、ot、survey、knlpmeans、report。
- 市场模块：[part03/run_all.py](../part02_market/run_all.py) 调度六个阶段，并运行 [audit_part03.py](../part02_market/audit.py)。
- 第12页 CPU 路径：[cached.py](../part03_fit/knlpmeans/cached.py)。它不导入模型编码器，但会验证整个缓存 manifest。
- 测试用途以 [tests/](../tests/) 和 [pytest.ini](../pytest.ini) 为准。没有被主入口调用、但被测试或 README 的可选 GPU 命令依赖的代码，不能判为废弃。
- 实测耗时来自 [execution.json](../outputs/submission/execution.json)；历史通过状态来自 [clean_run_verification.json](clean_run_verification.json)。本次没有再次执行这些验证。
- 数字要求仍以 [slide_numbers.md](slide_numbers.md) 为准；已有不一致见 [cleanup_report.md](cleanup_report.md)。结构调整不能通过改变统计口径消除这些差异。

“移出提交”指课程导出包不包含，或以后以普通新增提交调整当前树；**不表示删除 Git 历史**。本地目录大小、Git 跟踪文件大小和含历史的 Git 仓库大小分别统计，不能相加两遍。表中 MB/GB 为十进制；目录大小为文件逻辑长度之和，不是 NTFS 分配空间。

## 2. 根目录逐项盘点

盘点时根目录共 **27 项**（16 个目录、11 个文件；不含本次新增到 docs 内的提案）。第二列为“本地字节体积 / 其中 Git 跟踪文件体积”，包括隐藏目录及已忽略内容。

| 根目录项目 | 本地 / 已跟踪体积 | 是什么 | 最终主流程是否用到及依据 | 建议 | 理由与边界 |
|---|---:|---|---|---|---|
| `.git/` | 147.74 MB / 0 B | 本地 Git 历史、refs、索引；未作为工作树文件跟踪 | 计算不读；README 的 verify_repository.py 需要它验证预注册祖先及历史问卷对象 | 本地与正式 Git 仓库保留；普通作业 ZIP 可不装入 .git，但必须同时提供保留历史的仓库链接/独立历史载体 | 不得重写、压平或丢失预注册提交；纯 ZIP 无法执行历史审计。 |
| `.gitattributes` | 216 B / 216 B | 缓存、匿名问卷、发布结果的字节保留规则 | Git checkout 间接用到；cache/qwen、inputs、outputs/submission 的 SHA256 依赖原字节 | 保留原位置 | 结果子目录仍在 outputs/submission 下时现有匹配有效；不能把缓存换行规范化。 |
| `.gitignore` | 900 B / 900 B | 虚拟环境、私有 xlsx、临时结果与审计目录忽略规则 | 计算不读；提交隐私与干净导出依赖 | 保留并在未来迁移时核对规则 | 不等同于导出白名单，手动打包整个工作目录仍会泄露被忽略文件。 |
| `.local/` | 3.524 GB / 0 B | 干净副本、原 GPU artifacts、试跑结果和 pytest 缓存 | 当前主入口与 tests 不读取这些作为输入；pytest.ini 只把新缓存写在其中 | 移出课程提交；本机可继续保留，日后确认无用才清理 | 3.524 GB 中多数为工作副本；不能把这里的私有/临时内容打包。 |
| `.pytest_cache/` | 0 B / 0 B | 旧 pytest 缓存目录，当前为空 | 不使用；现配置写 .local/pytest-cache | 移出提交；可删除的开发缓存候选 | 目录本身没有实验信息；本次不删除。 |
| `.venv/` | 5.148 GB / 0 B | 原开发环境，含 GPU/Notebook 等包 | README 主流程不使用；原模块文档仍有 .venv 示例 | 移出提交；保留依赖声明而非环境目录 | 平台绑定且约 5.148 GB；不作为数据或模型缓存替代品。 |
| `.venv-reproduce/` | 444.84 MB / 0 B | 已验证 CPU 环境 | README 命令使用解释器；不需要交付已安装环境 | 移出提交，由锁定依赖重建 | 约 444.84 MB；这是环境体积，不是源代码体积。 |
| `AGENTS.md` | 4.32 KB / 4.32 KB | 开发代理约定，仍使用旧 Part 编号 | 主流程/pytest 不读取；开发助手会读取 | Git 开发库可保留；课程导出可排除；未来同步新的路径说明 | 仅 4.3 KB，不为省体积删除协作约束；预注册等研究资料不能混为开发规则。 |
| `archive/` | 677.05 MB / 21.70 MB | 旧 OT/Qwen 原型、旧输出、PR 草稿；另有未跟踪私有审计目录 | 最终调度器及三份测试没有读取归档；README 仅用它追溯 | 移出课程提交，保留原 Git 历史，不迁移进三部分有效代码 | 总 677.05 MB；其中实际跟踪仅 21.70 MB，655.35 MB 私有旧审计本就不应提交。 |
| `cache/` | 142.35 MB / 142.35 MB | 真实 Qwen 文档嵌入与 GPU 实验结果，全部在 cache/qwen | 主流程 cached.py 全 manifest 校验并读取向量/分配/指标 | 保留路径及完整缓存；不列作可直接删除项 | 142.35 MB；保证没有 GPU 的人也能复核第12页。 |
| `data/` | 322.72 MB / 322.72 MB | raw、processed、curriculum 三类输入 | 所有阶段或输入审计使用 | 推荐全部保留原位置；processed 精简仅列条件候选 | raw 不动；课程映射为人工来源不可随意重建；当前代码不是 raw-only 接口。 |
| `docs/` | 35.59 KB / 35.59 KB | PPT 数字、预注册、偏离、逐项复现报告与校验清单 | 数据/历史验证读取其中清单，老师靠其核对数字 | 保留；唯一新增本文件 | 预注册路径、内容、原提交一律不变；未来新增迁移说明不能覆盖预注册。 |
| `inputs/` | 6.38 KB / 6.38 KB | survey_first36.csv 及匿名导出来源/哈希 JSON | 问卷与 repository verifier 使用 CSV；JSON 为来源记录 | 保留原位置和原字节，只保留这36份匿名问卷作为发布输入 | 原始 xlsx 不需要进入课程包；禁止引入92行问卷或临时未脱敏 JSON。 |
| `notebooks/` | 983 B / 983 B | 01_Data_Audit_Integration.ipynb，只有标题及导包/显示解释器 | 不在 reproduce.py 或 tests 调用链中；并不执行清洗 | 移出提交；可删除的空壳 Notebook 候选 | 983字节，不应将它标作 The data 的正式实现；正式实现是两份脚本。 |
| `outputs/` | 430.02 MB / 51.00 MB | 冻结 Part02 报告/manifest/图、已发布快照、未跟踪运行沙盒 | 部分是输入锚点，部分是结果，不能整体删除 | 保留必要锚点与 submission；发布快照按01/02/03分类；reproduction* 移出提交 | 详见输出依赖与迁移表；磁盘430.02 MB，实际跟踪51.00 MB。 |
| `part03/` | 279.15 KB / 114.04 KB | 市场分析主程序/审计、旧报告工具、参考文献、五个结果浏览 Notebook | run_all.py→run_part03.py 六模块→audit_part03.py 直接运行 | 有效代码移动为 part02_market；报告工具/Notebook/旧依赖移出提交 | 课程 Part03 与 PPT 02 不同；不能直接把整个目录判成旧代码。 |
| `part04_bonus/` | 834.38 KB / 237.41 KB | OT、k-NLPmeans、问卷三个模块 | OT/问卷/Qwen CPU校验直接用；大量原算法代码被测试或可选GPU路径用 | 有效模块整体改名为 part03_fit；局部依赖文件合并 | 不再用 bonus 命名，避免老师把 The fit 主体误作附加实验。 |
| `publish_input_form_pr.tmp` | 2.80 KB / 0 B | 历史发布 PR 的临时脚本；Git 已忽略 | 主流程、tests、README 当前命令均不调用 | 移出提交；可删除的临时文件候选 | 不读取或执行其发布逻辑；没有计算复现用途。 |
| `pytest.ini` | 126 B / 126 B | 仅发现 tests，排除 archive/.local/outputs/cache，并指定缓存目录 | README 的 pytest 步骤直接使用 | 保留原位置 | tests 不移动时通常无需改；不能让归档/临时副本重新参与收集。 |
| `README.md` | 15.13 KB / 15.13 KB | 安装、顺序、引用、页码映射和差异总入口 | 教师与运行者入口 | 保留并在实施时同步三部分编号、负责人、代码与结果链接 | 现有数字口径与差异说明继续保留；提案不改它。 |
| `requirements-bonus.txt` | 380 B / 380 B | 旧 Bonus 未完全固定版本的附加依赖 | 根 README 主流程不装；可选旧文档可能仍有说明 | 合并意图到已固定的 requirements-embedding.txt 后移出提交 | 含 scipy/pytest 重复与 transformers 下限，不能作为已验证环境入口。 |
| `requirements-embedding.txt` | 289 B / 289 B | 原 Qwen GPU 环境的固定版本 | 根 README 可选 GPU 重跑命令使用；CPU 不需要 | 保留；明确是独立环境 | 不能与 CPU requirements 合并安装；二者 numpy/sklearn 等版本不同且各有用途。 |
| `requirements-lock.txt` | 510 B / 510 B | 干净 CPU 环境全部依赖约束 | README pip install -r ... -c ... 直接使用 | 保留 | 与直接依赖文件互补；不是应删除的重复文件。 |
| `requirements.txt` | 211 B / 211 B | CPU直接依赖，含测试与问卷读取包，固定版本 | 根 README 安装步骤直接使用 | 保留 | 特别保留 sklearn==1.8.0；改变版本可改变分组切分和第10页结果。 |
| `scripts/` | 348.72 KB / 128.89 KB | 主流程/导出/复现报告/校验与分散的领域代码 | 九份脚本都有主流程或 README 说明用途 | 保留编排和跨部分审计；领域脚本按迁移表移动 | audit_core.py 同时支持第3–6、9、11页，应作为共享核验脚本保留。 |
| `tests/` | 482.98 KB / 41.47 KB | 三份 pytest：OT、k-NLPmeans、配对输入实验 | README 明确运行，历史40项测试通过 | 保留原位置；同步 import 与 monkeypatch 路径 | 没有独立的 survey/slide_analysis pytest 文件，不能把这40项当作111条数字全覆盖。 |
| `数据技能自评与市场认知_36.xlsx` | 15.80 KB / 0 B | 原始问卷工作簿，Git忽略，可能含识别字段 | 只在可选重新脱敏命令用；正式主流程读匿名 CSV | 必须移出课程提交；本地私有保留，本次不移动或打开作答内容 | 只允许导出前36份；文件名不能作为隐私安全证明。 |

根目录的 `docs/` 包含预注册、偏离说明、数字清单、清理报告及三份核验/哈希 JSON，均保留；本提案不改变它们。根目录当前没有 `.agents/`、`.codex/` 或 `.github/` 实体目录，不把环境权限中出现的路径当成实际文件。

## 3. 关键子目录：什么能裁剪、什么不能

### 3.1 数据与冻结输出

| 路径 | 当前用途 | 推荐 |
|---|---|---|
| `data/raw/`：3 CSV，64.97 MB | 原始岗位、技能、描述；清洗和部分独立复算直接读取 | 原位置、原字节保留，不删除、不重命名、不就地换行转换 |
| `data/curriculum/`：3 CSV，12.45 KB | 43门课×27组、逐格证据和分组定义；OT输入 | 保留。它是人工整理来源，不能声称可由招聘 raw 自动重建 |
| `data/processed/`：15文件，257.73 MB | 冻结接口、复算输入、逐字段/矩阵比较基准；详见后表 | 推荐全部保留，避免把目录优化变成数据接口重写 |
| `outputs/column_inspection_report.md` | reproduce.py 复制到沙盒；complete_part02.py 将其纳入保护检查 | 保留原位置。它不是可随意清掉的旧结果 |
| `outputs/part02_manifest.json`、`part02_completion_manifest.json` | reproduce.py 读取/复制；市场代码与 Qwen 数据读取器使用原哈希 | 保留原位置和原字节。不是普通可覆盖运行日志 |
| `outputs/part02_completion_report.md` | 被 part03/protected_inputs.json 明确保护并由 reproduce.py 复制 | 保留原位置和原字节 |
| `outputs/data_cleaning_report.md`、`feature_preparation_report.md`、`eda_report.md`、`part02_quality_control.md` | 当前根目录文件主要供阅读；沙盒运行先生成对应报告，第二脚本再保护核验 | 体积很小，推荐保留并由 The data README 链接；不能据此删除生成这些报告的代码 |
| `outputs/eda_report_addendum.md`、`job_category_label_report.md`、`skill_normalization_review.md` | 数据整理的可读说明，当前根目录版本不是后续计算输入 | 保留作 The data 补充材料；若导出精简，标作可选，不再把链接留空 |
| `outputs/figures/`：13 PNG，1.07 MB | Part02 数据图，正式清洗脚本可重建；历史 manifest 记录图路径 | 推荐保留，The data README 直链；不为约1 MB收益改变旧 manifest 的语义 |
| `outputs/submission/`：150文件，49.83 MB | 149个被 manifest 覆盖的证据文件，外加 manifest 本身；非计算输入 | 按 PPT 分类发布，保留完整证据。现成数字可直接审阅 |
| `outputs/reproduction/`、`outputs/reproduction_sklearn18/` | 本地运行沙盒/版本诊断，均未跟踪 | 不提交。以 submission 的执行记录为本次成功基线，不把本地目录中任何 complete 标记都当作最终结果 |

`data/processed/` 中的大文件须分开判断：

| 文件 | MB | 读取/生成关系 | 不提交条件 |
|---|---:|---|---|
| `cleaned_jobs.csv` | 63.96 | audit_core、聚类去重、OT、Qwen 加载直接读取 | 不可直接省；若以后全 raw 重建，所有消费者须改指向已验证的运行沙盒 |
| `cleaned_skill_transactions.csv` | 55.76 | audit_core 复算标准化频率、排名、阈值 | 不可直接省；第5、6页证据会受影响 |
| `integrated_jobs.csv` | 62.06 | 第一清洗脚本生成；第二脚本按第一 manifest 审计；当前 reproduce 与 data manifest 还核对根目录冻结副本 | 可作为条件精简候选，但必须保留沙盒生成/审计及独立预期哈希 |
| `job_skills_long.csv` | 44.23 | 第一脚本生成；第二脚本的实际输入 oldlong | 只可不分发预生成副本，绝不能删掉运行时生成步骤 |
| `skill_normalization_map.csv` | 14.31 | 第二脚本生成的标准化追溯表；根目录副本用于冻结比较和验证 | 条件候选；生成后必须继续保留原词→规范词追溯能力 |
| `modeling_features.csv` | 4.47 | 第一脚本生成的未编码特征表；第二脚本审计，最终市场模型用别的接口 | 条件候选；不能误当作可以跳过第一脚本 |
| `skill_similarity_candidates.csv` | 0.15 | 第二脚本输出，待人工复核，不是已接受别名 | 条件候选；不得把候选当作新的合并规则 |
| `job_category_labels.csv` | 2.81 | 市场、OT、Qwen、独立统计的职位规则标签 | 保留 |
| `job_skill_matrix_rows.csv`、`job_skill_matrix_columns.csv` | 1.62 合计 | 所有矩阵对齐、词表、重复分组和校验接口 | 保留 |
| `job_skill_binary_matrix.npz`、`job_skill_tfidf_matrix.npz` | 1.69 合计 | 分析、测试、Qwen原始流程使用；体积很小 | 保留；不能只留TF-IDF并去掉二值矩阵 |
| `skill_frequency.csv`、`selected_skill_frequency.csv` | 3.24 合计 | audit_core 和问卷市场排名直接读取 | 保留 |
| `skill_exclusion_log.csv` | 3.44 | audit_core 复算539和9,136等标签条目 | 保留 |

当前 `docs/data_manifest.json` 逐个保护21个数据文件；`reproduce.prepare()` 又遍历根目录 processed 进行比较。因此“删掉副本、让循环自然少检查几个文件”不是合格的精简。候选五文件合计 **125.21 MB**；若以后选择不分发，必须引入显式生成文件清单、检查生成前后缺失项并验证生成结果，不能静默跳过断言。本文推荐结构不采用这一精简。

### 3.2 正式代码、测试和可选工具

| 当前文件/文件组 | 用途判定 | 处理建议 |
|---|---|---|
| scripts 下 `prepare_part02.py`、`complete_part02.py` | The data 真正实现，由 reproduce 复制后运行 | 移至 part01_data，代码字节保持；只改变教师看到的文件名，沙盒仍用历史文件名 |
| `scripts/clustering_deduplicated.py` | 第8页去重敏感性 | 移至 part02_market |
| `scripts/audit_core.py` | 第3–6、9、11页共用独立复算 | 保留 scripts，三部分 README 按页链接，不复制出两份实现 |
| `scripts/sanitize_survey.py` | README 可选脱敏步骤，主流程不需要 xlsx | 移至 part03_fit/survey；保留白名单和 nrows=36 |
| scripts 下 `reproduce.py`、`publish_results.py`、`build_cleanup_report.py`、`verify_repository.py` | 编排、发布、证据、数据/历史审计 | 原位置保留 |
| part03 下 `run_all.py`、`run_part03.py`、`audit_part03.py`、`protected_inputs.json`、`references/SOURCES.md`、`README.md`、`.gitignore` | 正式市场分析及文档/保护规则 | 随有效包移动；前三个脚本的具体改名见第6节 |
| part03 下 `review_cases.py`、`build_report.py`、`refresh_network_figure.py` | 旧 Part03 文档中可选的报告/作图工具；根主流程未调用，测试未导入 | 课程包可省；历史代码保留在原提交。若仍分发，应标“可选”并同步硬编码的 results 路径 |
| `part03/notebooks/03_1_Clustering.ipynb`、`03_2_Association.ipynb`、`03_3_Link_Analysis.ipynb`、`03_4_Classification.ipynb`、`03_5_Outlier_Quality.ipynb` | 五个结果查看器；不拟合模型，查找 part03/results，Jupyter不在CPU依赖入口中 | 课程包可省，不转移成五套独立实现；若保留，需改目录搜索与输出路径 |
| OT 下 `analysis.py`、`experiments.py`、`slide_analysis.py` | CPU主流程直接/传递使用；slide_analysis 从 experiments 导入 demand_vectors | 全保留。不能因 experiments 含旧搜索方法就整文件删除 |
| OT 下 `run.py`、`experiment_reports.py` | 主CPU命令未调用旧export入口，但 test_ot_alignment.py 导入并测试 | 保留；不能按“没在主命令出现”删除 |
| OT 下 `plots.py`、`experiment_plots.py` | run.py 可选绘图导入 | 小体积，一并保留，让保留的CLI仍完整；旧搜索不标作2,925全集证据 |
| k-NLPmeans 下 `cached.py` | CPU主流程独立缓存复算 | 必须保留 |
| k-NLPmeans 下 `algorithm.py`、`data.py`、`embedding.py`、`evaluation.py`、`reporting.py`、`text_inputs.py`、`paired.py`、`paired_reporting.py`、`run.py`、`__init__.py` | 原算法、README GPU入口及两份测试依赖 | 必须保留，才能交付“可复现代码”而非只有缓存读取器 |
| k-NLPmeans 下 `preflight.py`、`review_input_form.py` | 可选编码预检与配对审查；非CPU主链 | 推荐随算法保留并标可选，省掉它们收益很小 |
| k-NLPmeans 下 `input_form_protocol.json`、`INPUT_FORM_EXPERIMENT.md`、`README.md` | 冻结实验协议与算法解释；paired.py 用 with_name 读取协议 | 保留；协议内容与SHA不因目录美化改动 |
| survey 下 `run.py`、`__init__.py` | 36份问卷主/稳健性/描述检验 | 全保留，与预注册文档建立链接 |
| 三份 tests | OT与Qwen算法/输入/导出/网络隔离测试 | 不搬目录，修改内部导入；结构变更还需主流程证据对比，不能只跑pytest |

### 3.3 依赖文件不能简单按“重复”删除

保留根目录三份有效文件：`requirements.txt`（CPU直接依赖）、`requirements-lock.txt`（CPU全依赖约束）、`requirements-embedding.txt`（可选原GPU环境）。后两者不是重复文件。

以下是可合并或移出课程包的具体候选：

| 文件 | 问题/当前用途 | 替代与影响 |
|---|---|---|
| `requirements-bonus.txt` | 未固定的旧附加依赖，和GPU入口重叠 | 使用根固定GPU文件，旧安装说明一并更新 |
| `part03/requirements.txt` | 旧市场环境：如numpy 2.3.5、mlxtend 0.25.0，与已验证根CPU环境不同 | 合并安装说明到根CPU文件；不是把两份版本混装 |
| `part04_bonus/knlpmeans/requirements.txt` | scipy/pytest及模型包的宽松下限 | CPU入口用根CPU文件，GPU入口用独立GPU文件 |
| `part04_bonus/ot_alignment/requirements.txt` | numpy/pandas/scipy/POT等未完全固定 | 根CPU文件已覆盖 |
| `part03/requirements-report.txt` | 引用旧局部requirements，再加reportlab/PyMuPDF | 若旧PDF工具不提交则不需要；若保留PDF功能，须单列新的可选报告环境并验证，不能说根CPU锁已覆盖 |

## 4. 推荐目标结构

下面是后续实施目标，路径目前尚未建立。Python目录以 `part01_` 等开头便于 `python -m` 导入。每部分 README 首行标 PPT 标题、负责人和页码；代码只保留一份。

```text
.
├── README.md                         # 总入口：三部分、安装、运行、逐页链接
├── requirements.txt
├── requirements-lock.txt
├── requirements-embedding.txt        # 仅可选GPU环境
├── pytest.ini
├── .gitignore
├── .gitattributes
├── part01_data/                      # 01 The data · 王光超 · P3–6
│   ├── README.md                     # 数据/结果入口及历史Part02说明
│   ├── prepare.py                    # 原prepare_part02.py，字节不改
│   └── standardize.py                # 原complete_part02.py，字节不改
├── part02_market/                    # 02 The market · 马夕雯 · P8–11
│   ├── README.md
│   ├── .gitignore
│   ├── run_all.py
│   ├── run.py                        # 原run_part03.py
│   ├── audit.py                      # 原audit_part03.py
│   ├── clustering_deduplicated.py
│   ├── protected_inputs.json         # 仍核对沙盒内历史路径
│   └── references/SOURCES.md
├── part03_fit/                       # 03 The fit · 李子怿 · P12–17、20
│   ├── README.md
│   ├── ot_alignment/                 # 正式算法、全集实验、原有导出与绘图
│   ├── knlpmeans/                    # 算法、协议、CPU缓存验证、可选GPU入口
│   └── survey/                       # run.py、__init__.py、sanitize.py
├── scripts/
│   ├── reproduce.py                  # 唯一主编排入口
│   ├── audit_core.py                 # 跨The data/The market的数字复算
│   ├── build_cleanup_report.py
│   ├── publish_results.py
│   └── verify_repository.py
├── tests/                            # 原三份测试文件
├── data/
│   ├── raw/                          # 不动
│   ├── processed/                    # 推荐方案保留冻结接口
│   └── curriculum/                   # 不动，由The fit README直链
├── inputs/
│   ├── survey_first36.csv            # 仅匿名36份
│   └── survey_first36.json
├── cache/qwen/                       # 原位保留全部离线缓存和manifest
├── docs/                             # 所有现有文档保留
│   ├── survey_prediction_preregistration.md  # 路径/内容/提交均不动
│   ├── slide_numbers.md
│   ├── cleanup_report.md
│   ├── survey_deviations.md
│   └── ...                           # 原核验JSON及本提案
└── outputs/
    ├── part02_manifest.json          # 历史输入锚点，原位保留
    ├── part02_completion_manifest.json
    ├── part02_completion_report.md
    ├── column_inspection_report.md
    ├── ...                           # 原数据报告和figures，保留并直链
    ├── submission/
    │   ├── 01_data/core/
    │   ├── 02_market/                # input/clustering/association/network/
    │   │   └── ...                   # classification/outliers/audit/deduplicated
    │   ├── 03_fit/
    │   │   ├── ot/
    │   │   ├── knlpmeans/
    │   │   └── survey/
    │   ├── slide_ledger.csv
    │   ├── slide_ledger.json
    │   ├── execution.json
    │   ├── environment.txt
    │   ├── part02_verification.json
    │   ├── data_integrity.json
    │   └── manifest.json
    └── reproduction*/                # 本地生成，不分发
```

开发库可继续保留 AGENTS.md 与历史材料，但不放在教师阅读主入口；课程导出白名单不包含 archive、虚拟环境、本地副本、原问卷、临时文件或Notebook。**此方案不对旧历史执行 filter-repo、rebase、squash，也不把仓库重新初始化。**

为了降低风险，运行沙盒内部继续使用 `part02/part03` 阶段标记及当前结果布局；它们不是给教师浏览的提交目录。发布器负责把结果映射为PPT三部分。旧输出锚点留下来是为保证历史哈希检查，并非又增加一套最终结果。

| PPT部分/负责人 | 教师看代码 | 教师看结果 | 数据/协议补充 |
|---|---|---|---|
| 01 The data／王光超 | part01_data；scripts/audit_core.py 的P3–6复算 | outputs/submission/01_data/core；原outputs下数据报告和figures直链 | data/raw、processed、两份Part02 manifest |
| 02 The market／马夕雯 | part02_market；audit_core.py 的P9、11复算 | outputs/submission/02_market（含去重聚类） | references/SOURCES.md；页码与统计口径来自总README |
| 03 The fit／李子怿 | part03_fit/{ot_alignment,knlpmeans,survey} | outputs/submission/03_fit | data/curriculum、inputs、cache/qwen、原位预注册 |

## 5. “不必提交”候选及重建代价

时间是已有硬件记录或明确标注的估计，不是本次实测；下载、磁盘速度和平台差异另计。**保留Qwen缓存时CPU主流程约989.3秒（16.5分钟）**，其中Part02约154.9秒、Part03约645.3秒、去重聚类35.1秒、OT35.4秒、问卷110.8秒、Qwen缓存复核3.7秒。历史pytest为40项通过，本节不把安装时间计入分析耗时。

| 候选 | 可省体积/范围 | 不提交会否影响复现 | 需要恢复时如何做、多久 |
|---|---:|---|---|
| .venv、.venv-reproduce | 本地5.592 GB；均未跟踪 | 不影响代码/数据，须先安装环境 | CPU按根README安装；无安装耗时记录，常见约2–10分钟，有网速差异；GPU环境不在CPU必需路径 |
| .local 全目录 | 本地3.524 GB，未跟踪 | 不影响已发布主流程；其中原GPU artifacts 不等于必须的发布缓存 | 干净副本可重新导出；CPU结果约16.5分钟；原GPU artifacts只有选择重跑原实验才需恢复 |
| .pytest_cache、各 __pycache__、.local/pytest-cache | 缓存；前者当前空，后者3.7 KB，散落pyc约1.42 MB | 不影响 | Python/pytest自动生成，通常几秒；本次不触发 |
| publish_input_form_pr.tmp | 2.8 KB，未跟踪 | 不影响 | 不需要重建，不能执行它来完成结构整理 |
| AGENTS.md | 4.3 KB | 不影响教师运行；影响开发助手约定 | 开发Git库保留；课程包可省，无重建步骤 |
| 五份旧/局部依赖文件（第3.3节） | 886 B合计 | 按根README安装则不影响；旧README命令必须同步移除 | 无计算重建；保留根三份有效依赖文件 |
| 根Notebook和市场五个Notebook | 8.66 KB合计 | 不影响主流程/测试；会失去旧交互浏览界面 | 直接读发布CSV/PNG；不用重建Notebook，也不用安装Jupyter |
| part03 的旧PDF/案例/单图工具 | 35.73 KB | 根CPU流程不受影响；旧可选PDF功能不再交付 | 若要恢复，先约10.8分钟生成市场结果；单独排版耗时无记录，不承诺精确秒数 |
| archive 整体 | 本地677.05 MB；课程跟踪快照可省21.70 MB | 不影响主入口与现有tests | 原提交可追溯，最终复现不需要重新跑旧实验；私有审计655.35 MB禁止打包 |
| outputs/reproduction* | 本地379.02 MB，未跟踪 | 不影响；新运行应使用新目录 | 完整约16.5分钟；这部分原本就不在Git提交体积里 |
| data/processed 五个条件候选 | 125.21 MB | **当前不能直接省**：数据清单及冻结比较会受影响 | 先改为显式生成后验证；两步Part02约2.6分钟。job_skills_long仍必须在运行时生成 |
| 其余 processed 输入 | 132.52 MB | **推荐保留**；删除会破坏现有后续阶段、测试或数据验证 | 更彻底raw-only入口需重定向所有消费者并重做基线验证；约2.6分钟仅指生成，不代表改造已完成 |
| submission/part03/association/subgroup_rules.csv | 21.72 MB，发布物最大文件 | 不影响重新计算，但会失去70,723条规则的现成完整证据；现manifest将失效 | 重跑市场阶段约10.8分钟（原日志关联模块约9.1分钟）；可改为按需发布，推荐此次保留 |
| 其他 submission 结果/图 | submission总49.83 MB（含上一行） | 都可从主流程重建，但完全省略不利于老师对PPT审阅 | 保留一个正式快照即可，不同时交多个reproduction目录；重建总约16.5分钟 |
| outputs 下旧数据报告/figures中非锚点部分 | 很小，全部冻结报告+图也仅1.17 MB | 部分可省，四类输入锚点不能省；旧manifest引用需解释 | Part02约2.6分钟；推荐全留，省得少且教师阅读价值高 |
| cache/qwen | 142.35 MB | **不可整体省**，否则无GPU/模型的人不能运行第12页CPU复核 | 现有缓存复核3.7秒；原RTX4060 Laptop GPU实验记录2381.5秒（39.7分钟），不含未知的下载/安装耗时；无GPU重建时间未测，不能承诺 |
| cache/qwen/results 内非数值直读材料 | 条件上约38.42 MB | **当前不可直接删**，cached.py先检查所有manifest条目；删一份都会失败 | 只有单独设计精简缓存、保留全部所需向量/分配/指标/抽样/协议/来源并更新manifest后才可省；需重新CPU复核，不能删历史耗时依据 |
| 原问卷xlsx与旧未脱敏导出 | xlsx15.8 KB；私有审计另计 | 匿名CSV在则不影响 | 不需要重建原始私有数据；如组员私有重导出，nrows=36的小文件处理通常数秒（估计），不向老师索取IP/来源 |

缓存的“数值直接读取”至少包括两套向量分片、rows、results/run_metadata.json、sampling.csv，以及两种输入的 assignments.csv 和 metrics.csv。当前保留全部103文件，避免删除协议、摘要与审查证据导致只有数字没有方法出处。即使以后精简，也不改变float64精度、不用hash编码替代Qwen、不凭CPU重跑伪造原GPU的+14%/+113%耗时。

## 6. 每项移动/改名及同步修改清单

下列所有动作仍是提案。没有提到的当前文件默认保留，不用全仓库盲目替换“part03”，因为该字符串同时表示旧课程编号、历史日志、实际导入和PPT内容。

### 6.1 代码与文档

| 当前 → 目标 | 必须同步的代码路径/行为 | 测试及README同步 | 风险与控制 |
|---|---|---|---|
| scripts/prepare_part02.py → part01_data/prepare.py | reproduce.prepare() 从新文件取源，复制为沙盒内 scripts/prepare_part02.py；**源文件字节保持** | 新The data README只教用总入口；总README技术/页码表；未来AGENTS路径 | 中：第二脚本核对第一脚本字节及旧路径。保留沙盒历史路径可避免改动清洗规则、原manifest |
| scripts/complete_part02.py → part01_data/standardize.py | 同样复制为沙盒 scripts/complete_part02.py；市场run.py 的AST读取仍指沙盒旧路径；protected_inputs.json中的旧script键继续描述沙盒 | 总README、新The data README；无现成Part02单元测试，靠逐字段/矩阵比较与市场audit | 中高：不能把目录迁移顺带改成直接对根data运行；不要修改原脚本中历史路径而让字节哈希失效 |
| part03/run_all.py → part02_market/run_all.py | reproduce.py的命令路径改；其子进程文件名改为run.py/audit.py | 总README各部分运行与技术表、市场README | 中：父目录深度相同，默认项目根可保持；验证六阶段和audit确实都执行 |
| part03/run_part03.py → part02_market/run.py | run_all引用改；audit导入改为新同目录模块；正式命令仍按脚本路径执行以维持导入语义 | 市场README里所有直接stage命令；历史40测试不覆盖该入口，必须全流程审计 | 中：改变包导入方式时检查ROOT初始化；算法、种子、参数不变 |
| part03/audit_part03.py → part02_market/audit.py | 同目录import run_part03改为新run；run_all调用改；protected_inputs仍with parent定位 | 总README/市场README审计命令 | 中：不得通过关掉哈希断言使新目录“通过” |
| part03/protected_inputs.json → part02_market/protected_inputs.json | reproduce.prepare()的清单位置改；audit相邻读取自然跟随；**清单内沙盒历史键/哈希不改** | 市场README解释旧脚本键是兼容沙盒，不是漏改仓库路径 | 中：按仓库路径盲改键会破坏历史审计；若后续改算法须另立新证据版本 |
| scripts/clustering_deduplicated.py → part02_market/clustering_deduplicated.py | reproduce.py子命令路径改；默认--root仍为仓库根 | 总README第8页、市场README | 低中：比较9,548行队列与0.0264，不得改变先排零再去重顺序 |
| part03/{README.md,references/SOURCES.md,.gitignore} → part02_market/同名路径 | 源代码不读文献；.gitignore相对规则重新核对；README删旧安装/Notebook/PDF主入口 | 总README参考文献第6条与市场入口，全部相对链接 | 低：只调整有效导航，历史参数描述不能误写成PPT02即算法版本变了 |
| part04_bonus/ot_alignment/ → part03_fit/ot_alignment/（排除旧requirements） | reproduce的-m路径；模块内相对import保持；run.ROOT的parents[2]因深度相同保持；experiment_reports.py生成命令文案改 | test_ot_alignment.py四处模块import前缀；总README、OT README及新Fit README | 中：run/experiment_reports虽非主路径却被测试；保留旧可选CLI默认outputs/bonus路径并标“可选生成”，暂不再做第二次输出重构 |
| part04_bonus/knlpmeans/ → part03_fit/knlpmeans/（排除旧requirements） | reproduce的-m路径；相对imports/with_name协议路径保持；run.ROOT深度不变；可选CLI默认输出安全边界暂仍是outputs/bonus/knlpmeans | 两份test_knlpmeans*的import、函数内import、monkeypatch模块前缀；总README CPU/GPU命令、模块README/INPUT_FORM_EXPERIMENT.md、新Fit README | 中高：不要顺带重写冻结input_form_protocol.json或历史code_sha256；CPU完整验证与测试离线网络限制均要保留 |
| part04_bonus/survey/ → part03_fit/survey/ | reproduce的-m路径改；继续读inputs/survey_first36.csv和运行ot结果 | 总README第15页、新Fit README、问卷偏离文档中若有命令则同步 | 中：无专属survey pytest，须比较n=36/main_n=18和四项置换结果；预注册不改 |
| scripts/sanitize_survey.py → part03_fit/survey/sanitize.py | 默认inputs路径及nrows/字段白名单不变；用python -m part03_fit.survey.sanitize调用 | 总README可选脱敏命令与Fit README；现有tests未覆盖此脚本，迁移时核对匿名CSV哈希 | 中：不把原xlsx纳入提交，不改变前36份定义 |
| 新增part01_data/README.md、part03_fit/README.md | 无计算依赖；按负责人、页码、代码、输出索引组织 | 总README三部分入口；Fit链接原位预注册/缓存/课程数据 | 低：导航新增，不复制原数据或预注册文件 |
| 五份旧依赖、六个Notebook、三个旧报告工具、archive → 课程包排除 | 导出白名单；不改变正式模块依赖；不重写Git历史 | 总README/市场README删除指向未交付工具的必跑命令；开发AGENTS可保留在开发库 | 低到中：先移除文档承诺，再省文件；若工具仍被保留，就不能同时省掉它专属依赖 |

**为什么不直接修改两份清洗脚本里的路径：** 当前 complete_part02.py 明确读取 `scripts/prepare_part02.py`、核对其hash及第一阶段输出；市场程序还用AST读取 `scripts/complete_part02.py` 的规则。在新的教师目录保持两份源文件字节不变，由reproduce在可写沙盒建立历史名字，是最小的兼容方案。直接运行新位置的清洗文件不是推荐命令；总入口继续复制raw并保护源数据。

`scripts/audit_core.py`、`scripts/verify_repository.py` 及 `tests/` 不移动。预注册文档不改名、不移动、不复制出“新版”；Fit README只链接它。整个Fit包只改根目录名前缀，不进一步拆散算法文件，避免制造循环导入。

### 6.2 发布结果逐项映射

推荐**保持原运行目录布局**，发布时进行下列一对一映射，不复制两份最终结果。不存在“搬完发布文件就能不管生成器”的捷径。

| 当前发布路径 → 目标发布路径 | 发布/报告要改 | 测试与README、风险 |
|---|---|---|
| outputs/submission/core/ → outputs/submission/01_data/core/ | publish_results.py的源→目标映射；ledger新增/更新published_source | 总README P3–6与P9/11共享证据链接；低，内容不变 |
| outputs/submission/part03/ → outputs/submission/02_market/ | 保持input/clustering/association/network/classification/outliers/audit子结构；运行源仍是reproduction/part03 | 总README P8–11；市场README；中，audit结果哈希有相对路径，不能误改其历史内容 |
| outputs/submission/deduplicated/ → outputs/submission/02_market/deduplicated/ | 显式映射，不能误与全量clustering合并表 | 第8页两个口径分列；低中，避免0.0319/0.0264混用 |
| outputs/submission/ot/ → outputs/submission/03_fit/ot/ | 映射OT表和md；问卷计算输入仍读取运行目录ot | P13/14/16/17/20；低，不能把发布路径当成计算依赖 |
| outputs/submission/knlpmeans/ → outputs/submission/03_fit/knlpmeans/ | 只映射CPU复核输出，cache/qwen仍原位 | P12与Fit/Qwen文档；低，缓存不是这三个小结果文件 |
| outputs/submission/survey/ → outputs/submission/03_fit/survey/ | 映射匿名结果，不导出xlsx/临时JSON | P15；低中，重新检查36份输入及匿名字段 |
| submission根的ledger、manifest、执行记录等 → 原位保留 | publish重新生成文件路径清单和hash；build_cleanup_report区分run_source与published_source，并使用同一映射，避免两套手填表 | 总README、cleanup_report的证据链接；中，111条来源逐项必须存在；历史execution命令保留实际运行命令，不改写成没执行过的新命令 |

当前 `build_cleanup_report.py` 直接读取 `run/part03/...` 等；这些计算读取路径在推荐方案下可以保留。应给发布证据提供明确的新路径字段/链接，不能将输入读取字符串与教师看到的路径混成一个“全局替换”。`.gitattributes` 已覆盖 `outputs/submission/**`，保持新结果仍在其下；输出manifest必须在发布后重新生成。没有现成的发布映射专项测试，未来须检查111条证据路径与150文件范围，不只看命令退出码。

`data/raw/`、`data/processed/`、`data/curriculum/`、`inputs/`、`cache/qwen/` 和原outputs冻结锚点均不移动，因此现有输入manifest的键与数据哈希不必改。Qwen README若更新源代码链接，先核对该文件是否在其manifest范围；冻结GPU元数据里的旧路径属于历史事实，用当前说明建立映射，不重写历史实验记录。

## 7. 体积测量与调整后估算

测量方法：递归统计实际文件长度，用 `git ls-files` 区分跟踪项；没有读问卷作答内容。未遇到无法计数的路径。不含压缩ZIP估计；CSV、向量、PNG压缩率不同，不给未经实际打包验证的压缩承诺。

| 口径 | 当前 | 推荐后（估算） | 说明 |
|---|---:|---:|---|
| 本机整个目录，含.git、两环境、私有工作区、忽略结果 | **10,837,963,290 B = 10.838 GB = 10.094 GiB** | 本次仍为原体积加本提案 | 本次没有删除本地文件，不能声称磁盘已省10GB |
| 当前Git跟踪工作树555文件，以现磁盘字节计 | **538,358,397 B = 538.36 MB = 513.42 MiB** | 三部分改名自身几乎不省体积 | CRLF和新增README会造成小幅差异 |
| 推荐课程快照：保留全部数据/Qwen/正式证据，排除archive与可选开发材料 | 同上 | **约516.61 MB，取整约517 MB** | 538,358,397 − 21,700,743（跟踪archive）− 49,592（AGENTS/旧依赖/Notebook/报告工具），再加少量导航文档 |
| .git历史/索引本地占用 | **147.74 MB** | 不承诺缩小；普通提交后可能略增 | 删除当前树文件不会抹除旧blob；Git历史必须保留 |
| 推荐快照加当前量级的历史 | 约686.10 MB（当前跟踪树+.git） | **约664.35 MB，取整约665 MB** | 是估算的新干净工作树+历史，不含环境和运行沙盒；未实际clone/重打包测量 |
| 条件精简：推荐快照再省processed五文件 | — | **约391.40 MB** | 要先完成显式重建/核验改造；不属于本次推荐交付大小 |
| 进一步不发布完整subgroup_rules.csv | — | 上行再省21.72 MB，约369.68 MB | 会降低审阅便利，需要发布manifest与说明同步，推荐先保留 |

推荐保留完整缓存，故不把理论可省38.42 MB的Qwen材料计入517 MB目标。根outputs非submission仅约1.17 MB，保留比重写历史输出路径更划算。重复计算不能把“总submission 49.83 MB”和其中“subgroup_rules 21.72 MB”各减一次。

若在全新目录执行推荐主流程，除约517 MB提交文件与约148 MB历史外，还需约445 MB CPU环境和约375 MB量级的运行沙盒；总量约1.5 GB起，临时数组/下载缓存另计。因此“作业包约517 MB”不等于“运行只占517 MB”。

## 8. 后续实施的验收条件（本次不执行）

1. 先只做导航、目录和发布映射迁移；不改变统计代码、包版本、种子、输入顺序或协议。root README按三位负责人和PPT三部分给入口；第12页k-NLPmeans归入The fit。
2. 两份Part02源文件保持字节，沙盒兼容旧文件名；所有冻结数据/原manifest的校验仍有效。不得修改data/raw，更不能靠删除protected检查解决路径失败。
3. 用新干净导出目录及根CPU锁运行总入口，确认8个阶段都成功、Part03原1,780项检查继续通过、40项现有测试继续通过；迁移还应验证发布路径，避免“测试通过但老师链接打不开”。
4. 比较全部111条ledger：确定性结果保留原精度；相同固定种子的随机结果保持；2,925枚举仍是27组选3。分类测试岗位仍1,116；聚类12,069/9,548与OT9,656分母不混用。
5. 现有差异继续记录：随机技能档案83.7%并不等于PPT85%；MLE随机课表95.15%；Spark敏感性DA/MLE排序变化；“53组”、深度学习第12名等已知表述问题不能在迁移中隐藏。
6. 匿名问卷仍36份、主样本18、主p=0.0015998400159984002；四项检验逐项一致。原xlsx/私有审计不进入导出；历史扫描继续不出现92行合成问卷。
7. 预注册原文件 `docs/survey_prediction_preregistration.md` 与提交 `e8f5618b2e47e6a3db0e03d98636e569a1f63aba` 原样，后者继续是main祖先；提供可核查的Git历史，纯ZIP不能替代历史审计。
8. 断开模型下载路径仍能用全部Qwen缓存完成CPU复核；比较向量、row映射、5种子9548样本匹配与轮廓，保留原GPU耗时证据。
9. 发布后重新核对manifest及所有文档链接，只交一份权威结果快照。若以后采用processed/缓存精简，另行验证，不能将尚未实施的391 MB估计写成已通过的版本。

本提案基于静态引用与已有运行证据。推荐结构的运行验证属于未来实施验收，本次未声称它已经可运行，也没有改动现有已通过的提交。

