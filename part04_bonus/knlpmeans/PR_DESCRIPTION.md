## 问题与实现

为岗位技能数据新增 k-NLPmeans：周期性把簇内抽取式摘要重新编码为质心，参与后续岗位分配。
同一条命令在去重主分析及有效全量上，对比 TF-IDF + K-means、嵌入 + K-means 和 k-NLPmeans，
输出多种子质量、稳定性、解释性代理指标，以及每个最终簇的可读摘要和来源矩阵行号。
本 PR 以远程 `main` 为基线，只增加 Bonus 模块、测试和 Bonus 输出。

## 论文方法与改编

依据 [arXiv:2502.09667v5](https://arxiv.org/abs/2502.09667v5) 第 3.1 节及算法 1，
实现 Centroid extractive / multiple，独立编写，没有复制作者代码。

- 三方法只使用同一 719 项 canonical skills。将每个岗位的技能列表构造成一条 `Skills: ...` 档案；
  摘要抽取完整档案并拼成段落，不使用职位标题或原始职位描述，避免额外信息和启发式标签泄漏。
- 以规范化档案嵌入与簇均值的余弦相似度排名，取 q=5 条，确定性去重并记录来源。
  这是对结构化技能数据的适配，并非原始招聘描述的句子抽取；重复档案的频数仍参与均值计算。
- 默认初始化后执行 120 次更新，在第 20/40/60/80/100 次用同一编码器重嵌入摘要，第 120 次用数值均值。
  这落实论文实验描述的“五次摘要”，明确处理其伪代码在末轮可能再摘要的歧义。
- 所有方法固定相同预算，每种子一次 k-means++。不在摘要前提前收敛退出；数值质心不重新归一化。
  摘要步骤可能增加 SSE，记录完整 trace；空簇使用最远点修复。
- 所有方法均对最终成员重新抽取说明段落，与参与算法的历史摘要分开保存。
- 编码后端可替换，默认本地 `Qwen/Qwen3-Embedding-0.6B`；无 LLM 生成或外部生成 API。
  仅实现静态 Centroid 变体，未实现 TextRank、LSA、mini-batch 或 k-LLMmeans。

## 数据规则与公平比较

加载时核对 Part 02 manifest、矩阵维数和行/列映射，三张岗位表按 job_link 严格断言顺序一致。
CSV 仅允许 Git checkout 的 CRLF/LF 差异；实际和 manifest 哈希都记录。

当前数据 12,217 行，剔除 5 行缺失技能，以及额外 143 行不含 719 词表内技能的零向量。
有效全量为 12,069 行；按 summary_group_id 保留第一条后为 9,548 行。
classified 分别为 5,552 / 4,143 行；其标签只是职位名规则产生的辅助评估，不能称真值。
原始数据、Part 02、课程及问卷目录均未改动，不读取待审核同义词表。

- **质量**：相同评价岗位在共同嵌入空间、共同 TF-IDF 空间上的余弦轮廓系数；classified 子集 ARI/NMI 仅作辅助。
- **稳定性**：五种子两两 ARI/NMI；按 summary_group_id 和 linkedin_job_id 传递闭包抽 80% 组，固定初始化种子 42，比较共同岗位。
- **解释性**：各方法采用相同 q 的最终抽取器，报告摘要技能覆盖率及簇内减簇外出现率，提供来源行。
  这些是代理指标；README 给出隐去方法名、两人评价可读性/代表性/区分性的人工复核方式。
- 报告所有种子的均值/标准差，以及相对两基线的配对差值和 bootstrap 区间。
  区间只刻画固定数据上的初始化差异；稳定性配对相关，不作独立样本推断。

## 新增文件

| 文件 | 作用 |
| --- | --- |
| `part04_bonus/knlpmeans/__init__.py` | 模块入口说明 |
| `part04_bonus/knlpmeans/data.py` | 只读加载、manifest 校验、统一过滤、主/全量口径、重复组闭包抽样 |
| `part04_bonus/knlpmeans/embedding.py` | 编码协议、Qwen/SentenceTransformers 本地后端、离线 HashEncoder、内存去重缓存及向量校验 |
| `part04_bonus/knlpmeans/algorithm.py` | 共用 Lloyd 循环、抽取器、摘要更新、空簇修复及历史 |
| `part04_bonus/knlpmeans/evaluation.py` | 质量、标签一致性、稳定性及解释性代理 |
| `part04_bonus/knlpmeans/reporting.py` | 跨种子汇总、配对区间、比较报告与最终簇摘要 |
| `part04_bonus/knlpmeans/run.py` | argparse CLI、两种口径三方法实验、运行元数据及逐表说明 |
| `part04_bonus/knlpmeans/README.md` | 完整方法改编、公式口径、限制、离线及 GPU 复现命令 |
| `part04_bonus/knlpmeans/requirements.txt` | 本模块额外依赖，不要求远程具有本地 Bonus 起步文件 |
| `part04_bonus/knlpmeans/PR_DESCRIPTION.md` | 本 PR 说明的本地副本 |
| `tests/test_knlpmeans.py` | 真实数据小子集的 16 项离线测试；阻断网络连接 |
| `outputs/bonus/knlpmeans/README.md`、`.gitignore` | 输出口径说明及模型/缓存排除规则 |
| `outputs/bonus/knlpmeans/offline_smoke_300/metrics.csv`、`aggregate.csv`、`paired_deltas.csv` | 各次运行指标、汇总和配对差值；各附同名 markdown 分母说明 |
| 同目录 `assignments.csv`、`summaries.csv`、`stability.csv`、`iteration_trace.csv` | 岗位分配、最终摘要、稳定性配对和迭代记录；各附同名 markdown |
| 同目录 `comparison.md`、`cluster_summaries.md` | 可读比较报告及首个预先指定种子的每簇摘要 |
| 同目录 `run_metadata.json`、`summary_history.json` | 参数/输入哈希/包版本/成本及算法中的历史摘要 |

## 验证命令与结果

```powershell
python -m pytest -q
python -m part04_bonus.knlpmeans.run --backend hash --limit 300 --k 6 --seeds 0 1 2 3 4 --iterations 120 --summary-every 20 --output outputs/bonus/knlpmeans/offline_smoke_300
```

- `16 passed`，约 3 秒，小于两分钟。覆盖真实数据规则、映射错误、manifest 错误、分组抽样、
  与 sklearn K-means 一致性、摘要确实参与分配、提前收敛不会跳过摘要、最终来源属于最终簇、
  空簇、非有限嵌入、标签隔离、稳定性交集/空交集、编码后端配置、配对种子对齐及端到端只读性。
- Windows joblib 有一条物理核心数检测警告，回退逻辑核心数，不影响测试。
- 离线真实数据子集完成 2 个口径 × 3 方法 × 5 种子的主拟合和对应组抽样拟合，
  产生 30 组指标、180 个最终簇摘要以及完整报告，约 5 秒；无空簇修复。
- 流程示例中，去重小样本的哈希空间 silhouette：嵌入 K-means 0.1538，k-NLPmeans 0.1649；
  种子稳定性 ARI 为 0.6611 / 0.7492。全量口径前 300 条的 silhouette 则为 0.1445 / 0.1390。
  这说明报告会保留改善及退步，不挑选单一结果。

**这些数值来自哈希后端，只用于验证流程，不能作为 Qwen 或真实岗位聚类提升的证据。**
真实 Qwen 嵌入尚未运行；按 AGENTS.md 由组员在本机 GPU 运行后审阅并提交结果。

## 本机 GPU 运行

在 `D:\dm-project` 切换本 PR 分支，激活 `.venv` 后：

```powershell
python -m pip install -r requirements.txt -r part04_bonus/knlpmeans/requirements.txt
# 例：CUDA 12.8 wheel；请按显卡驱动选择 PyTorch 官方 CUDA wheel。
python -m pip install --upgrade torch --index-url https://download.pytorch.org/whl/cu128
python -c "import torch; print(torch.__version__, torch.cuda.is_available()); assert torch.cuda.is_available()"
$env:HF_HOME = Join-Path $env:LOCALAPPDATA 'huggingface'
python -m part04_bonus.knlpmeans.run --backend sentence-transformers --model Qwen/Qwen3-Embedding-0.6B --device cuda --batch-size 16 --k 8 --seeds 0 1 2 3 4 --iterations 120 --summary-every 20 --summary-sentences 5 --output outputs/bonus/knlpmeans/qwen_k8
```

首次下载模型后可加 `--local-files-only` 并设置 `HF_HUB_OFFLINE=1`、`TRANSFORMERS_OFFLINE=1`。
GPU 正式实验不加 `--limit`；建议预先指定 k=6/8/10 的敏感性分析，分别写入新输出目录。
`--model` 可替换模型或本地路径，`--revision` 可固定模型 commit。
默认长度 4096，超长文本会截断；调整长度/batch size 及 prompt 的命令和解释见模块 README。
所有摘要仍是抽取式，不调用 LLM；不提交权重、缓存或密钥。
