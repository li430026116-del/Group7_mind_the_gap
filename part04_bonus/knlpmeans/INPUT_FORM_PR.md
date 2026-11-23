## 问题与行为

旧 qwen_k8 的技能清单实验中，k-NLPmeans 没有明确综合优势，首种子7/8簇与嵌入基线使用同一组摘要来源。
新增一个运行前冻结参数的配对实验：同一批岗位分别输入技能清单和原始职位描述，在去重主分析及全量敏感性分析中，
同时比较 TF-IDF + K-means、Qwen 嵌入 + K-means、k-NLPmeans。
描述摘要抽取可追溯的真实句子，供算法更新与三方法的最终解释共同使用。

本 PR 基于 `bonus-knlpmeans`。真实嵌入按任务要求留给组员在本机 GPU 运行，因此先以 draft 提交。
当前不能回答长描述上是否有真实优势；没有用哈希结果支持这一结论。

## 文件与作用

- `part04_bonus/knlpmeans/input_form_protocol.json`：固定 Qwen revision、k=8、五种子、120轮、5次摘要更新、抽样、TF-IDF与句子策略；正式运行拒绝参数漂移。
- `text_inputs.py`：两输入共同过滤与行对齐；显式 token 长度审计；保留字符位置的确定性分句；句子去重、每岗位最多一句、摘要长度预算；只统计句子实际出现的规范技能。
- `paired.py`：一条命令运行两输入、两口径、三方法；共用轮廓样本和重复组抽样；保存协议、输入/代码哈希、版本、文档/句子/摘要向量、全部主运行及组子抽样分配/轨迹。
- `paired_reporting.py`：同种子方法差与跨输入交互差、最大岗位交集簇匹配、来源重合、方法名盲评材料和待人工复核的中文结论草稿。
- `preflight.py`：只加载固定版本 tokenizer 的数据长度预检，不计算嵌入。
- `INPUT_FORM_EXPERIMENT.md`：实验口径、长文本处理、限制、GPU命令和复现说明；本文件为PR说明。
- `algorithm.py`、`evaluation.py`：增加可选句子抽取器及原文偏移，保留旧技能默认行为；描述覆盖率不借用来源岗位全部技能。
- `run.py`、`reporting.py`、`README.md`：新入口 `--experiment input-form` 与输入类型对应的报告说明。
- `tests/test_knlpmeans_input_form.py`：真实数据小子集上的离线配对、缺失过滤、冻结协议、截断与来源、摘要质心、交互差和中间结果复算测试。
- `outputs/bonus/knlpmeans/input_form_preflight/`：固定 tokenizer 的输入统计和审计；不包含模型权重或嵌入。
- `outputs/bonus/knlpmeans/input_form_validation.md`：离线验证结果与尚待完成的GPU/人工阅读工作。

## 固定口径与已确认的数据事实

剔除5行缺失技能及143行词表外全零岗位；剩余12,069条均有描述，两种输入完全配对。
主分析按 summary_group_id 保留原矩阵行序第一条，共9,548条；同时报告 full。
组抽样按描述组及 linkedin_job_id 的传递闭包，不拆重复组；三个方法与两个输入共用样本。

预检使用 revision `97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3` 的真实 tokenizer。
去重描述中位717.5 tokens、技能36；全量描述中位750、技能38。最长描述3813 tokens，小于4096，**本数据无文档截断**。
仍明确实现右截断及special-token预算审计；被切断的半句不进入抽取候选。
旧 qwen_k8 的模型版本未记录，因此本次技能控制也重跑，不把旧结果直接拼入配对对比。

描述包含技能清单以外的信息，也可能复述职位名和公司模板；只读 job_summary，不拼接 job_title。
启发式标签结果只能辅助审计。两输入各自空间的原始轮廓值不可直接横比；另提供同一技能 TF-IDF 参考空间。
主要比较 k-NLPmeans 相对嵌入 K-means 的增量；交互差是描述性结果，不能证明纯粹的长度因果效应。
真实优势须结合质量、稳定性、首种子全部簇的人工阅读及成本；没有优势也会明确报告。

## 已执行验证

```powershell
.\.venv\Scripts\python.exe -m pytest -q
python -m part04_bonus.knlpmeans.run --experiment input-form --backend hash --limit 80 --output outputs/bonus/knlpmeans/input_form_offline_k8
.\.venv\Scripts\python.exe -m part04_bonus.knlpmeans.preflight --local-files-only
git diff --check
```

离线测试24项通过（两分钟内）。固定k=8、种子0–4、120轮的hash流程约15秒完成，
配对全量80/去重77条，完成60次主运行和60次重复组子抽样。
测试从保存的向量与样本复算轮廓系数、从子抽样分配复算交集稳定性，并确认输入哈希不变。
未修改 data/raw、data/processed 或Part02脚本，未覆盖旧 qwen_k8。

## 本机 GPU 运行命令

仓库根目录 PowerShell，使用已有 CUDA 虚拟环境：

```powershell
.\.venv\Scripts\python.exe -m pip install -r part04_bonus/knlpmeans/requirements.txt
.\.venv\Scripts\python.exe -m part04_bonus.knlpmeans.run --experiment input-form --backend sentence-transformers --device cuda --batch-size 16 --revision 97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3 --k 8 --seeds 0 1 2 3 4 --iterations 120 --summary-every 20 --summary-sentences 5 --max-length 4096 --sample-fraction 0.8 --silhouette-sample 1000 --output outputs/bonus/knlpmeans/qwen_input_form_k8
```

正式运行不加 --limit。缓存齐全可加 --local-files-only。显存不足可减batch-size，选新输出目录重跑；不改k/种子/轮数。
查看顶层 review_summary_zh.md、input_form_deltas.csv、matched_clusters.csv 和各输入的 comparison.md。
由两人独立填写 blind_review.csv 后解盲，补充最终结论，明确回答在哪种输入上更有价值及原因。
如两输入均未显示一致的数值与阅读改善，就如实报告没有明确额外价值。

每个CSV均附口径Markdown。artifacts/ 内的大向量、稀疏矩阵和文本缓存自动被运行目录的.gitignore排除；
保留本机复核，通过 artifact_manifest.json 校验。提交运行报告和最终结论，不提交模型权重或嵌入缓存。
