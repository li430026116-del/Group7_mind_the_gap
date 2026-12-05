# k-NLPmeans 岗位技能聚类

新增的技能清单/职位描述配对实验见 [INPUT_FORM_EXPERIMENT.md](INPUT_FORM_EXPERIMENT.md)。
使用 `python -m part04_bonus.knlpmeans.run --experiment input-form --device cuda --output outputs/bonus/knlpmeans/qwen_input_form_k8` 一次运行两输入。
正式模型 revision、k=8 和五个种子已预先固定；真实嵌入由组员在本机 GPU 运行。以下说明原有技能实验入口。

实现 [Summaries as Centroids for Interpretable and Scalable Text Clustering](https://arxiv.org/abs/2502.09667v5)
第 3.1 节及算法 1 的 **Centroid extractive / multiple** 变体。原理是周期性抽取簇摘要，
用同一个编码器重新编码摘要，并将该向量作为下一次分配的质心。其余轮次执行普通欧氏 K-means。
摘要无需 LLM，不存在生成 API 调用。默认本地编码器为 `Qwen/Qwen3-Embedding-0.6B`。

## 数据约束

只读使用 Part 02 的二值技能矩阵、TF-IDF 矩阵、行列映射、类别标签和 cleaned_jobs 的分组字段。
加载时核对 manifest SHA-256；CSV 允许 Git checkout 导致的纯 CRLF/LF 差异，并同时记录实际哈希和原哈希。
先严格验证矩阵维数、row_index、column_index 以及各表 job_link 顺序，再过滤岗位。

当前快照 12,217 个岗位、719 项技能：

- 排除 5 个 `skills_missing=True` 岗位。
- 另有 143 个岗位的技能均未进入 719 技能词表，矩阵同样全零；三种方法统一排除。
- 有效全量：12,069 个岗位，其中 classified 为 5,552 个。
- 主分析：有效岗位按 `summary_group_id` 保留矩阵行顺序中第一条，共 9,548 个，其中 classified 为 4,143 个。
- 全量分析保留重复岗位，用于检查重复数据影响。两种口径分别运行、分别报告。

三种方法都只能看见这 719 项已确认 canonical skills。文本按固定列序构造成
`Skills: python; sql; communication.`，不使用职位名、职位描述、类别名、公司或链接作为特征。
`skill_similarity_candidates.csv` 不会被读取。低频词表外技能也不单独提供给嵌入方法，保证信息对等。
原 TF-IDF 在全量数据上拟合，仅用于无监督分析；本文的稳定性实验也不是监督学习测试集评估。

## 相对论文的改编

| 改编 | 具体实现及原因 |
| --- | --- |
| 原始文本变成技能档案 | 原数据以技能矩阵为分析接口。把每个岗位的 canonical skills 模板化为一条抽取单元；不抽职位描述，避免标题关键词和额外信息引入比较偏差。这是技能文本适配，不是原始招聘描述的逐句摘要。 |
| 只实现 Centroid 抽取器 | 按规范化档案向量与簇均值的余弦相似度，选前 q 条完整档案，拼成一段。使用论文允许的确定性抽取方法；未实现 TextRank、LSA、LLM 版或 mini-batch 版。 |
| 输出去重及确定性并列规则 | 簇均值仍保留全部档案的频数；输出只保留不同的档案文本，并列按原始行顺序。避免重复招聘产生相同句子。少于 q 条不同档案时全部返回。 |
| 精确调度 | 先 k-means++ 初始化并分配，再执行 T 次更新。默认 T=120、l=20，在 20/40/60/80/100 更新摘要，第 120 次数值更新；这对应论文实验文字中的五次摘要，明确避免伪代码在 120 再摘要的歧义。初始化不计入更新预算。 |
| 固定预算 | 不因早期标签不变退出，否则可能跳过后续摘要。三个方法都使用 120 次更新和每种子一次 k-means++ 初始化，`n_init=1`；不选最有利重启。嵌入 K-means 与 k-NLPmeans 初始向量完全一致。 |
| 距离 | 文档与摘要嵌入均 L2 归一化；分配用平方欧氏距离；数值均值不重新归一化。因此这是普通 Lloyd K-means，与 spherical k-means 不同。 |
| 空簇及终止 | 从非单例簇中取最远点修复空簇，并记录修复次数。达到预算后返回最后一次分配和实际分配用质心。最终标签不保证收敛；trace 中记录 changed_rows。摘要步骤可能提高 SSE，不做单调下降假设或只保留改进。 |
| 最终解释 | 所有方法均对最终成员重新抽取摘要；这份最终解释不再更新质心。摘要更新历史单独保存，不把历史摘要误称为最终簇解释。 |
| 本地模型与离线测试 | 编码接口可替换；哈希后端只验证流程。真实嵌入由组员在 GPU 上运行，遵守 AGENTS.md。 |

这是独立实现，没有复制论文代码；方法依据为 arXiv v5（2026-02-06），并非声称复现论文中的所有表格。

## 公平比较与判断依据

固定同一口径、719 技能、k、种子列表、初始化次数和迭代预算，比较：

1. Part 02 TF-IDF + K-means。
2. 同一批本地嵌入 + K-means。
3. 同一批本地嵌入 + k-NLPmeans。

不根据启发式类别数量设置 k。默认 k=8 是预先指定的探索值，建议对 k=6/8/10 都运行并完整报告。
种子默认为 `[0,1,2,3,4]`，工具内固定的评价抽样种子为 42。每种方法都获得相同 q 的最终摘要。

| 目标 | 指标与分母 | 解读 |
| --- | --- | --- |
| 质量 | 同一批最多 1,000 个岗位的余弦 silhouette，分别在共同嵌入空间及共同 TF-IDF 空间计算 | 两个参考空间交叉检查；不能把各方法在各自空间的 SSE 当作可比较质量。嵌入空间指标仍可能偏向嵌入方法。 |
| 标签一致性 | 仅 classified 岗位的 ARI/NMI，明确 classified_n | 标签由职位名规则产生，只是辅助一致性检查，不能称准确率或真值。 |
| 初始化稳定性 | 所有种子两两比较 ARI/NMI；分母为该口径全部岗位 | 簇编号任意置换不会影响指标。 |
| 样本稳定性 | 每种子抽 80% 重复连通组，固定初始化种子 42；两次抽样交集上的 ARI/NMI | 连通组由 summary_group_id 和 linkedin_job_id 的传递闭包形成，避免同一重复组被拆分。不把此过程当训练/测试分割。 |
| 解释性代理 | 摘要技能覆盖率：对每个岗位计算被摘要技能覆盖的比例，然后簇内平均、各簇等权平均 | 衡量代表性，不能单凭高覆盖率判断易读性。 |
| 解释性代理 | 摘要技能簇内出现率减簇外出现率，按簇内技能频次加权，各簇等权平均 | 衡量区分性；同时输出来源行号，人工可核验。 |
| 成本 | 共享文档编码耗时、每次 fit 耗时、新摘要编码数、总耗时 | 编码器有跨运行内存缓存，耗时受运行顺序及硬件影响；该数字不作为严格的无缓存速度竞赛。 |

输出跨种子均值和样本标准差，及 k-NLPmeans 相对两个基线的配对差值、2,000 次配对种子 bootstrap 区间。
区间只反映固定数据上的初始化不确定性，5 个种子并不足以做强统计结论。
稳定性中的多个配对共享运行，不视为独立样本，因此只报告描述统计。

无监督指标不能证明最终岗位类别一定正确。建议两位组员在隐藏方法名、随机展示顺序下对摘要的
可读性、代表性、区分性各打 1–5 分，报告均分和分歧。主分析优先看去重结果，检查全量结果是否相符；
如果质量、稳定性、解释性结论冲突，报告取舍。不能仅挑选最佳 k、最佳种子或单项指标宣称提升。

## 安装及本机 GPU 命令（PowerShell）

在 `D:\dm-project` 的本任务分支中执行。使用 Python 3.11+，推荐 AGENTS.md 中的 Python 3.12。
创建/激活项目 `.venv` 后安装基础和本模块依赖；PyTorch 按本机显卡驱动选择官方 CUDA wheel。
下面是 CUDA 12.8 wheel 的例子，CPU 版 torch 不会提供 CUDA：

```powershell
Set-Location D:\dm-project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -r part04_bonus/knlpmeans/requirements.txt
python -m pip install --upgrade torch --index-url https://download.pytorch.org/whl/cu128
python -c "import torch; print(torch.__version__, torch.cuda.is_available()); assert torch.cuda.is_available()"
python -m pytest -q
```

首次使用真实模型需要下载权重；缓存放在仓库外。以下在两个完整口径上执行三种方法、5 个种子和组抽样，
每个输出 CSV 都自动附带分母说明；不加 `--limit`：

```powershell
$env:HF_HOME = Join-Path $env:LOCALAPPDATA 'huggingface'
python -m part04_bonus.knlpmeans.run --backend sentence-transformers --model Qwen/Qwen3-Embedding-0.6B --device cuda --batch-size 16 --k 8 --seeds 0 1 2 3 4 --iterations 120 --summary-every 20 --summary-sentences 5 --output outputs/bonus/knlpmeans/qwen_k8
```

也可替换 `--model` 为其他 SentenceTransformers 模型名或本地模型路径。文档、抽取单元、摘要必须始终用同一编码器；
`--prompt` 同时应用于文档和摘要，默认空字符串。默认 `--max-length 4096`，过长文本由模型截断；
若摘要接近此长度应增大限制并控制 batch size。模型、revision、已解析 commit、prompt、长度和包版本写入 metadata。
严格重复实验可传 `--revision <模型提交SHA>`，并保持依赖版本、设备和参数一致；GPU 浮点计算不保证跨硬件逐位相同。

模型已缓存后，断网运行：

```powershell
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
python -m part04_bonus.knlpmeans.run --model Qwen/Qwen3-Embedding-0.6B --device cuda --local-files-only --k 8 --seeds 0 1 2 3 4 --output outputs/bonus/knlpmeans/qwen_k8_offline
```

k 敏感性分析（使用缓存模型）：

```powershell
foreach ($clusterCount in @(6, 10)) {
    python -m part04_bonus.knlpmeans.run --model Qwen/Qwen3-Embedding-0.6B --device cuda --local-files-only --k $clusterCount --seeds 0 1 2 3 4 --output "outputs/bonus/knlpmeans/qwen_k$clusterCount"
}
```

输出目录须在 `outputs/bonus/knlpmeans/` 内且为空，防止覆盖其他 Part 或已有结果。
真实结果请由组员审核后提交；不提交权重、模型缓存或 API 密钥。无需 API 密钥。

## 离线验证

测试只需要 numpy、pandas、scipy、scikit-learn 和 pytest，运行时不导入真实模型库。
测试在真实 Part 02 小子集上执行、阻断 socket 联网，完整命令：

```powershell
python -m pytest -q
python -m part04_bonus.knlpmeans.run --backend hash --limit 300 --k 6 --seeds 0 1 2 3 4 --iterations 120 --summary-every 20 --output outputs/bonus/knlpmeans/my_offline_smoke
```

`hash` 是固定 384 维词哈希，**不是 Qwen 模型，也不能作为语义质量证据**。
`--limit` 取每个口径的前 N 条，专为快速验证，可能存在顺序偏差，不能当全量实验结果。
真实后端只做接口 mock 验证；未在自动测试中下载、运行 Qwen。

## 输出

| 文件 | 用途 |
| --- | --- |
| `comparison.md` | 三方法均值/标准差、两种稳定性及解释限制 |
| `cluster_summaries.md` | 首个预先指定种子的每个最终簇的一段技能摘要，附大小和来源行号 |
| `metrics.csv` / `metrics.md` | 每口径、方法、种子的指标和分母 |
| `aggregate.csv` / `aggregate.md` | 指标跨种子汇总 |
| `paired_deltas.csv` / `paired_deltas.md` | k-NLPmeans 减基线的配对差值及 bootstrap 区间 |
| `stability.csv` / `stability.md` | 两种扰动的所有运行配对，含交集大小 |
| `assignments.csv` / `assignments.md` | 所有种子的岗位原始 row_index 到簇编号的映射 |
| `summaries.csv` / `summaries.md` | 所有种子的最终摘要、来源、簇大小及解释性代理 |
| `iteration_trace.csv` / `iteration_trace.md` | 数值/摘要更新、SSE、标签变化数及空簇修复数 |
| `summary_history.json` | 参与算法的历史摘要及来源，与最终展示摘要明确区分 |
| `run_metadata.json` | 输入哈希、参数、模型配置、依赖版本、口径数量和总成本 |

`Encoder` 协议只有 `encode(texts) -> ndarray`。自定义编码器通过 `MemoizedEncoder` 统一验证维数、
有限性和非零向量并归一化；`HashEncoder` 和 `SentenceTransformerEncoder` 是现有两个后端。
