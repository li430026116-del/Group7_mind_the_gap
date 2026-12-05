# OT 补充分析：映射敏感性与新增一门课

## 先说结论

五类岗位的完整远近排序对映射扰动不完全稳健，不能把原排序当作固定结论。 必修 + 全部选修、medium 全置 0时排序为：Data Scientist（0.2931） < Data Analyst（0.3847） < ML Engineer（0.4560） < Data Architect（0.5631） < Data Engineer（0.5641）。

Data Engineer 加全部选修后覆盖率上升、OT 距离也变大的现象在全部映射情景下仍成立。

## 固定口径与边界

沿用主分析：27 个技能组、去重样本拟合的 PPMI + SVD 余弦代价（维数见 run_metadata.json，默认 64）、精确平衡 OT。主分析按 summary_group_id 全局保留第一条，排除 skills_missing，再取 classified；full 保留重复。岗位标签是职位名规则产生的启发式标签。各实验只变供给，代价矩阵和对应样本的需求固定。

供给按课程—技能组映射次数计数，再归一化；覆盖率为 Σ bⱼ1[sⱼ>0]，分母为各岗位类的技能组提及总数，不是岗位达标率。全部选修仍是假设能修完目录内所有选修的宽松口径。仅使用岗位和课程映射数据，未读取或使用 data/survey/，未改动问卷预测预注册文档。

## 1. 映射敏感性

证据表有 9 个 medium 格子、2 个 low 格子。分别把 medium、low 全置 0/1，再把两者共同全置 0/1，加上原映射共七个情景；只在内存副本调整。high、note 与证据表未列出的格子保持原值。

本次所有 medium/low 原值均为 1，因此三种置 1 情景与 baseline 完全一致；实际只有四种不同映射。证据表的 note=0 格子没有 medium/low 置信度，不将其擅自变为 1。以下极端设定是确定性的压力测试，不是置信区间；OT 归一化使其也不构成所有逐格翻转组合的上下界。

### 去重主分析：从近到远的排序

| 映射情景 | 只修必修 | 必修 + 全部选修 |
|---|---|---|
| 原映射 | Data Scientist < Data Analyst < ML Engineer < Data Engineer < Data Architect | Data Scientist < Data Analyst < ML Engineer < Data Engineer < Data Architect |
| medium 全置 0 | Data Scientist < Data Analyst < ML Engineer < Data Engineer < Data Architect | Data Scientist < Data Analyst < ML Engineer < Data Architect < Data Engineer |
| low 全置 0 | Data Scientist < Data Analyst < ML Engineer < Data Engineer < Data Architect | Data Scientist < Data Analyst < ML Engineer < Data Engineer < Data Architect |
| medium + low 全置 0 | Data Scientist < Data Analyst < ML Engineer < Data Engineer < Data Architect | Data Scientist < Data Analyst < ML Engineer < Data Engineer < Data Architect |

原映射/各置 1 情景相同。距离接近时微小扰动就可能交换名次；完整距离、覆盖率与最小相邻距离差见 mapping_sensitivity_summary.csv、mapping_sensitivity_rankings.csv。

### Data Engineer：加全部选修的变化

| 映射情景 | 必修 OT → 全选修 OT | OT 变化（后−前） | 必修覆盖 → 全选修覆盖 | 覆盖变化 | 现象仍成立 |
|---|---:|---:|---:|---:|---|
| 原映射 | 0.4947 → 0.5140 | +0.0192 | 47.8% → 67.6% | +19.9 个百分点 | 是 |
| medium 全置 0 | 0.5603 → 0.5641 | +0.0038 | 35.5% → 55.4% | +19.9 个百分点 | 是 |
| low 全置 0 | 0.4947 → 0.5393 | +0.0446 | 47.8% → 63.2% | +15.5 个百分点 | 是 |
| medium + low 全置 0 | 0.5603 → 0.5941 | +0.0337 | 35.5% → 51.0% | +15.5 个百分点 | 是 |

覆盖只看某组是否有至少一门课映射；OT 还看所有组在归一化供给中的占比。新增选修会改变这些占比，因此覆盖增加与结构对齐改善不必同向。

### 保留重复样本及不计基础供给的复核

下面逐口径比较各映射情景与该口径的原排序；分母为七种映射（其中三种置 1 与原映射重复），不应当作为成功率。

| 样本 | 供给口径 | 原排序仍相同的情景数 |
|---|---|---:|
| deduplicated | 只修必修 | 7/7 |
| full | 只修必修 | 7/7 |
| deduplicated | 必修 + 全部选修 | 6/7 |
| full | 必修 + 全部选修 | 7/7 |
| deduplicated | 必修（不计数学、统计供给） | 5/7 |
| full | 必修（不计数学、统计供给） | 5/7 |
| deduplicated | 必修 + 全部选修（不计数学、统计供给） | 7/7 |
| full | 必修 + 全部选修（不计数学、统计供给） | 7/7 |

- deduplicated / 计入数学统计供给：Data Engineer 现象在七种映射下均成立。

- deduplicated / 不计数学统计供给：Data Engineer 现象在七种映射下均成立。

- full / 计入数学统计供给：Data Engineer 现象在七种映射下均成立。

- full / 不计数学统计供给：Data Engineer 现象在七种映射下均成立。

## 2. 新增一门课：穷举 1–3 个未覆盖技能组

本实验使用原始最终映射，独立于上面的映射扰动。‘完全未覆盖’按当前基准定义：只修必修时允许补某些选修已覆盖的组；全选修基准只允许补整个目录未覆盖的组。两种基准各自选最优组合，不把同一门新课加两次。

一门新课映射到 k 个组时，对每组各加 1，其他组计数不变；总供给由 S 变成 S+k，再归一化。穷举 k=1、2、3 的全部组合；目标是五类岗位 OT 距离的算术平均，每类权重 1/5，不按岗位数量加权。按去重样本选择；full 只复核相同组合。1e-12 内的并列报告并列数，并以组 ID 字典序固定选择。

| 基准 | 零覆盖组数 | 穷举组合数 | 原供给计数 S |
|---|---:|---:|---:|
| 只修必修 | 15 | 575 | 22 |
| 必修 + 全部选修 | 10 | 175 | 56 |

### 每个 k 的最优组合（去重主分析）

| 基准 | k | 技能组 | 平均 OT：前 → 后 | 降幅 | 相对降幅 | 并列最优数 |
|---|---:|---|---:|---:|---:|---:|
| 只修必修 | 1 | 大数据生态 | 0.4110 → 0.3863 | 0.0247 | 6.0% | 1 |
| 只修必修 | 2 | 大数据生态 + ETL 与数据管道 | 0.4110 → 0.3667 | 0.0443 | 10.8% | 1 |
| 只修必修 | 3 | 大数据生态 + ETL 与数据管道 + Spark | 0.4110 → 0.3495 | 0.0615 | 15.0% | 1 |
| 必修 + 全部选修 | 1 | ETL 与数据管道 | 0.4056 → 0.3944 | 0.0112 | 2.8% | 1 |
| 必修 + 全部选修 | 2 | AWS + ETL 与数据管道 | 0.4056 → 0.3843 | 0.0213 | 5.3% | 1 |
| 必修 + 全部选修 | 3 | AWS + ETL 与数据管道 + Scala | 0.4056 → 0.3747 | 0.0309 | 7.6% | 1 |

### 1–3 组范围内最优组合的逐类影响

**只修必修**：大数据生态 + ETL 与数据管道 + Spark；平均 OT 0.4110 → 0.3495。

| 岗位 | OT 前 → 后 | OT 降幅 | 相对降幅 | 覆盖前 → 后 |
|---|---:|---:|---:|---:|
| Data Analyst | 0.3913 → 0.3516 | +0.0396 | +10.1% | 59.3% → 66.6% |
| Data Scientist | 0.2555 → 0.1999 | +0.0556 | +21.8% | 68.7% → 78.6% |
| Data Engineer | 0.4947 → 0.4156 | +0.0792 | +16.0% | 47.8% → 68.1% |
| ML Engineer | 0.3938 → 0.3360 | +0.0578 | +14.7% | 60.8% → 71.2% |
| Data Architect | 0.5197 → 0.4446 | +0.0752 | +14.5% | 45.7% → 64.4% |

保留重复样本，仍使用上述去重样本选出的组合：平均 OT 0.4158 → 0.3556，降低 0.0602（14.5%）；在 full 所有候选中排第 2。

作为复核，full 自身最优组合为 大数据生态 + ETL 与数据管道 + Scala，平均 OT 0.3553，仅比上述组合低 0.000238。改善方向仍成立，但具体最优组合受重复岗位权重影响。

**必修 + 全部选修**：AWS + ETL 与数据管道 + Scala；平均 OT 0.4056 → 0.3747。

| 岗位 | OT 前 → 后 | OT 降幅 | 相对降幅 | 覆盖前 → 后 |
|---|---:|---:|---:|---:|
| Data Analyst | 0.3638 → 0.3434 | +0.0203 | +5.6% | 68.9% → 75.0% |
| Data Scientist | 0.2395 → 0.2078 | +0.0317 | +13.2% | 83.5% → 89.8% |
| Data Engineer | 0.5140 → 0.4779 | +0.0361 | +7.0% | 67.6% → 85.6% |
| ML Engineer | 0.3921 → 0.3603 | +0.0318 | +8.1% | 80.3% → 91.4% |
| Data Architect | 0.5187 → 0.4840 | +0.0348 | +6.7% | 68.5% → 83.3% |

保留重复样本，仍使用上述去重样本选出的组合：平均 OT 0.4109 → 0.3801，降低 0.0308（7.5%）；在 full 所有候选中排第 1。

### 解释限制

**这是本模型下的推演，不是课程设计建议。** 搜索只在 27 组、现有课程映射和固定共现几何下找组合；不检验这些组能否合成一门合理课程，也没有课程容量、课时、学分、师资、先修关系或真实学习效果。k=3 会比 k=1 增加更多映射计数，因此跨 k 的优势同时包含了供给总计数假设，不能解释为等课时下的教学收益。最优值来自同一招聘样本上的枚举，full 与去重样本重叠，不是独立外部验证；也未联合优化映射不确定性。PPMI 共现不证明技能可替代，余弦代价不一定满足三角不等式。

## 产物与复现

- `mapping_sensitivity_*.csv`：全部情景指标、排序、Data Engineer 现象判定、供给与改动审计。
- `single_course_candidates.csv`：全部候选及五类岗位结果；可复核全局最优，而非只给贪心搜索结果。
- `single_course_best.csv`、`single_course_impacts.csv`：每个 k 最优及逐类影响；`single_course_eligible.csv`：候选资格。
- `experiments_metadata.json`：输入哈希、搜索范围、目标与并列规则；每份 CSV 配同名中文说明。
- `../figures/ot_mapping_sensitivity.png`：映射敏感性；`../figures/ot_single_course_comparison.png`：新增前后。白底、灰色和 #E8710A，3200×1800，200 dpi。

```powershell
.venv/Scripts/python.exe -m part04_bonus.ot_alignment.run --extensions
.venv/Scripts/python.exe -m pytest -q
```
