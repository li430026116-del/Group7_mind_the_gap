# AGENTS.md

STAT 4073 Data Mining Project 2：数据岗位技能挖掘与课表覆盖度。
三人分工：Part 02 预处理（已完成）、Part 03 核心模块、Part 04 进阶方法与 Bonus。

## 环境

- CPU 提交流程：Python 3.11，独立环境 `.venv-reproduce`，命令见根目录 README。
- 基础依赖：`requirements.txt` 与 `requirements-lock.txt`；可选原 GPU 环境：`requirements-embedding.txt`。
- 云端沙箱可能无法下载 Hugging Face 模型。测试必须能离线运行，不得依赖网络。

## 目录约定

| 路径 | 用途 | 规则 |
| --- | --- | --- |
| `data/raw/` | Kaggle 原始数据 | 只读 |
| `data/processed/` | Part 02 输出 | 只读，哈希记录在 `outputs/part02_*manifest.json` |
| `scripts/prepare_part02.py`、`scripts/complete_part02.py` | Part 02 流水线 | 不要修改，不要带覆盖参数重跑 |
| `data/curriculum/` | 课程到技能的映射表（人工填写） | 只读，由组员维护 |
| `data/survey/` | 问卷导出数据 | 只读 |
| `part04_bonus/<模块名>/` | Bonus 代码 | 新代码写在这里 |
| `outputs/bonus/<模块名>/` | Bonus 输出 | 结果表、报告 |
| `outputs/bonus/figures/` | Bonus 图表 | PNG，dpi 200 |
| `tests/` | pytest 测试 | |

不要改动其他 Part 的文件夹。

## Part 02 输出接口（只读）

| 文件 | 内容 |
| --- | --- |
| `data/processed/job_skill_binary_matrix.npz` | CSR 稀疏矩阵，12,217 行 × 719 列，0/1 |
| `data/processed/job_skill_tfidf_matrix.npz` | 同形状的 TF-IDF 矩阵（全量数据拟合，L2 归一化） |
| `data/processed/job_skill_matrix_rows.csv` | 矩阵行映射：`row_index, job_link, skills_missing, ...` |
| `data/processed/job_skill_matrix_columns.csv` | 矩阵列映射：`column_index, canonical_skill, distinct_job_count, percent_all_jobs, idf` |
| `data/processed/job_category_labels.csv` | `job_link, job_title, job_category, classification_status, ...` |
| `data/processed/cleaned_jobs.csv` | 清洗后的岗位表，含 `summary_group_id`、`linkedin_job_id` |
| `data/processed/cleaned_skill_transactions.csv` | 每行一个 `job_link, canonical_skill`，含低频技能 |

## 数据使用规则

1. 矩阵行顺序、`job_skill_matrix_rows.csv`、`job_category_labels.csv` 三者按 `job_link` 一一对应。读入后先断言一致。
2. `skills_missing=True` 的 5 行在矩阵里是全零行，聚类和相似度计算前要排除。
3. `job_category` 是按职位名正则生成的启发式标签，不是真值。`classification_status` 取值为 classified、ambiguous、unclassified，评估只用 classified 的行。不得把职位名关键词当作预测这些标签的特征。
4. 重复岗位：`summary_group_id` 标记重复的职位描述，`linkedin_job_id` 标记重复编号。任何训练集测试集切分必须按组切分。聚类的主分析按 `summary_group_id` 去重（每组保留第一条），同时报告全量结果。
5. `data/processed/` 里的 TF-IDF 是全量数据拟合的，只能用于无监督分析。有监督任务要在训练集上重新拟合。
6. `skill_similarity_candidates.csv` 只是待人工审核的候选，不是已确认的同义词，不得直接用来合并技能。

## 代码规矩

- 随机种子默认 42；多种子实验用显式列表，如 `[0, 1, 2, 3, 4]`。
- 每个模块能从命令行运行：`python -m part04_bonus.<模块名>.run`，路径和参数用 argparse 传入。
- 用 `pathlib` 基于仓库根目录拼路径，不写绝对路径。
- 关键步骤写中文注释，函数写 docstring。
- 不提交模型权重和 API 密钥。用户明确要求的离线结果/嵌入缓存只发布到 `cache/qwen/`，必须有 SHA256 清单；其他临时缓存不提交。密钥从环境变量或 `.env` 读取。
- 每个输出 CSV 配一份简短的 markdown 报告，写清分母和口径。
- 测试命令：`python -m pytest -q`，必须离线、两分钟内跑完，用真实数据的小子集。

## 工作方式

- 一个任务一个分支、一个 PR。
- PR 描述用中文逐个说明新增文件的作用、运行了什么命令、主要结果。
- 需要真实嵌入模型的步骤，在 PR 里写清本机运行命令，由组员在本机 GPU 上运行后提交结果。
