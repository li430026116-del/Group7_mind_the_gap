# 输入形式配对实验（运行前固定）

问题：在同一批岗位上，k-NLPmeans 相对普通嵌入 K-means 的增量，是否在职位描述上比技能清单上更大？
旧 qwen_k8 的技能实验没有明确综合优势，首种子 7/8 簇与嵌入基线来源相同。
旧记录的 revision/resolved_revision 均为空，因此只作历史背景；本实验用同一固定 revision 同时重跑两输入。
真实 GPU 结果尚未产生，不能提前断言长文本更有价值。

## 固定协议与数据

机器可读设置：[input_form_protocol.json](input_form_protocol.json)。正式运行拒绝覆盖其中的实验参数；
仅 hash 或指定 limit 的 smoke 可以改变参数，并强制标注不能推断真实效果。

- Qwen/Qwen3-Embedding-0.6B，revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`。
  SHA 来自准备实验时本机已缓存的 snapshot；不假定旧 qwen_k8 一定使用该版本。
- k=8，seeds=[0,1,2,3,4]，每种子一次 k-means++，120 次固定更新。
  k-NLPmeans 在 20/40/60/80/100 轮使用摘要质心，最后一轮数值均值；不承诺 SSE 单调或最终全部收敛。
- q=5，空 prompt，4096 tokens，默认 batch size=16。显存不足可在运行前减 batch size；不改实验参数。
- silhouette 固定种子42选1000岗位；重复连通组抽80%，用0–4产生五个样本，初始化固定42。
  两输入、三方法共用这些行和顺序。
- 只读 cleaned_jobs.csv 的 job_summary；仅规范 CRLF/CR 为 LF，不附加 job_title、job_category、公司等列。
  没有根据结果过滤模板、停用句或标题；描述本身可能回声职位名，标签 ARI/NMI 只能作有污染风险的辅助审计。
- 先验证 Part02 manifest 和行序。共同剔除5条缺失技能、143条词表外零技能向量；描述缺失亦共同剔除。
  当前12,069条配对全量均有描述；主分析按 summary_group_id 保留原矩阵顺序第一条，9,548条。
  full 保留重复。组抽样按 summary_group_id 与 linkedin_job_id 的传递闭包，不拆重复组。
- 技能 TF-IDF 沿用只读719维矩阵。描述 TF-IDF 在配对全量有效文本上拟合一次，所有口径及子抽样复用；
  英文停用词、unigram、min_df=2、max_df=1、max_features=30000、sublinear_tf=True、L2。
  无监督场景允许全量拟合；零 TF-IDF 行计数而不单独筛除，保持配对。

## 长文本与真实句子

使用固定 revision 的 fast tokenizer，先保留 special tokens 所需预算，再取右截断前缀，
边界子串重新 token 化确认不超4096。文档嵌入和描述 TF-IDF 使用相同的有效文本。
length_audit.csv 保存每岗位原/有效文本哈希、字符数、token数和截断标记；preflight 可在不加载模型权重时审计全量数据。
这会丢弃过长描述尾部，是本实验的明确限制；不据结果切换成滑窗或重新调长度上限。

已用固定 revision 的本地 tokenizer 完成全量只读预检：两输入均 **0 条截断**。
去重描述中位717.5 tokens、技能36；全量描述中位750、技能38；最长描述3813、最长技能202。
所以当前数据的文档编码使用完整描述，截断策略只是在未来输入超限时生效。
统计见 `outputs/bonus/knlpmeans/input_form_preflight/input_statistics.csv`，未加载模型权重或计算嵌入。

技能抽取保持旧实现：与簇文档均值最接近的5条不同技能档案。
描述按换行，或句末 .!? 后空白且下一字符为大写/数字进行确定性分句；只丢弃纯标点片段。
它不是语言学意义上的完美分句，会保留标题、项目符号和模板行。每句保留原文 [start,end) 字符位置。
只有完整落在有效前缀内的原句可被抽取，截断产生的半句不进入候选。

句子用相同 Qwen、prompt 和长度配置编码，以与当前簇的文档嵌入均值余弦相似度排序，
并列按岗位原序及原文位置处理。完全相同句子去重；每岗位最多一句；按排名贪心添加，
拼接后超4096则跳过该句，最多5句。全部句子不满足预算时明确失败，不悄悄改变策略。
这一策略同时用于 k-NLPmeans 迭代和三方法最终解释，避免只给目标方法更好的摘要器。
技能档案拼接保持旧行为，若超过4096则模型右截断；完整原文及实际可见前缀在 encoded_texts.jsonl 审计。

摘要技能覆盖/区分度：技能清单沿用来源档案技能集合；描述仅对实际抽取句子匹配719规范短语，
大小写不敏感并要求词边界。不把来源岗位的全部技能算成摘要已提及，也不引入未经确认的同义词。
该匹配会漏掉改写、别名、复数，故两个输入的覆盖率不可视为同一尺度的可读性测量。

## 比较与结论规则

每种输入复用 qwen_k8 的双共同空间 cosine silhouette、classified-only 启发式ARI/NMI、
摘要技能代理、跨种子和组抽样稳定性、配对种子 bootstrap（2000次，95%）。
新增原技能 TF-IDF 中的 silhouette_skill_anchor_cosine，为六种划分提供同一参考空间；它偏向技能结构，不能独立裁决。

主要看去重口径中 Δ(input)=k-NLPmeans−embedding_kmeans，继而按相同种子计算
Δ(descriptions)−Δ(skills)。两输入的原始空间不同，不能横比原始 silhouette；交互差也是描述性的，
不证明单纯长度的因果效应。输入同时改变了信息内容、词汇和抽取单元。
与 TF-IDF 的比较用于区分嵌入表示收益；full 用于检查重复文本敏感性，不是独立复现。

matched_clusters.csv 用最大岗位交集匹配簇号，再报告划分ARI、归属重合、摘要来源集合和实际文字是否相同，
直接复查旧实验“7/8相同来源”的现象。摘要短或技能覆盖高不能直接算更可读。
固定首种子0的去重簇，为两位评阅者生成随机顺序的 blind_review.csv、blind_contexts.jsonl；
用成员原文和其他摘要判断可读性、代表性、区分性，各1–5分，先独立评分再解盲，保留分歧。

最终 review_summary_zh.md 必须回答：哪种输入上更有价值、证据是什么、为什么或为什么没有。
运行器生成数值证据和待人工复核的草稿，不捏造评分。质量与阅读证据一致才能写本次描述适配更有价值；
若没有一致改善，写“两种输入均未显示明确额外价值”；若指标冲突，写清取舍。
可能的机制包括结构化技能均值近似、职责语句提供语境、招聘模板主导或均值更新消除摘要扰动；都应结合记录验证。

## 本机命令（PowerShell，仓库根目录）

```powershell
# 使用已有 CUDA 环境；依赖安装见本模块 README
.\.venv\Scripts\python.exe -m pip install -r part04_bonus/knlpmeans/requirements.txt

# 可选：只读 tokenizer 预检，不加载模型权重；已有本地缓存时使用 --local-files-only
.\.venv\Scripts\python.exe -m part04_bonus.knlpmeans.preflight --local-files-only --output outputs/bonus/knlpmeans/input_form_preflight_local

# 正式：一次重跑两输入、两个口径、三方法；revision 也由冻结协议校验
.\.venv\Scripts\python.exe -m part04_bonus.knlpmeans.run --experiment input-form --backend sentence-transformers --device cuda --batch-size 16 --revision 97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 --k 8 --seeds 0 1 2 3 4 --iterations 120 --summary-every 20 --summary-sentences 5 --max-length 4096 --sample-fraction 0.8 --silhouette-sample 1000 --output outputs/bonus/knlpmeans/qwen_input_form_k8

# 无网络离线流程验证；这些结果不用于模型结论
.\.venv\Scripts\python.exe -m part04_bonus.knlpmeans.run --experiment input-form --backend hash --limit 80 --output outputs/bonus/knlpmeans/input_form_smoke_local
.\.venv\Scripts\python.exe -m pytest -q
```

正式运行不加 --limit。离线模型缓存齐全时可以加 --local-files-only。
已有非空输出目录将被拒绝，失败记录保留 status=failed，重试选新目录；没有不透明的自动续跑。
模型/OOM错误不自动换后端，正式 GPU 结论不能混用 smoke。可减少 batch size 后在新目录完整重跑。

## 中间结果和复现

顶层保存协议及哈希、代码哈希/Git commit、包版本、请求的不可变模型SHA、可获取的 resolved_revision、
设备与CUDA、开始时间、输入哈希、共同岗位与抽样、对比表及盲评材料。
每输入保存30次主运行和30次组子抽样的全部岗位分配、全部更新轨迹/历史摘要、最终摘要及原句位置。
artifacts/ 留存实际文档、句子映射、文档/句子/摘要向量、描述词表IDF和稀疏TF-IDF，
用 artifact_manifest.json 校验文件。句子矩阵float32磁盘映射，归一化文档/摘要float64；不承诺跨CUDA版本逐比特相等。
计算成本拆分文档编码、句子编码、fit、解释与评价；缓存及运行顺序会影响耗时。

输出目录自带 .gitignore 排除所有 artifacts/；这些是本地复核缓存，不提交模型权重或大向量。
组员提交CSV、配套Markdown、JSON审计和完成后的结论，保留本机 artifacts/ 或放在组内约定的非Git存储中。
不要直接把 outputs/bonus/knlpmeans/ 整目录提交，以免混入旧 qwen_k8 或无关实验。
