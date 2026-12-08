# 课程—岗位需求最优传输（CPU / 离线分析）

沿用原型的岗位共现 PPMI + SVD 技能向量，使用 POT 精确平衡 OT。没有 GPU、模型下载或标题预测特征。共现次数使用 float64，避免 uint8 溢出。PPT 的全集实验由 slide_analysis.py 实现，以下 run.py 为可选基础/旧扩展入口。

## 运行

依赖未安装时先准备环境；分析和测试本身完全离线：

```powershell
.venv-reproduce/Scripts/python.exe -m pip install -r requirements.txt -c requirements-lock.txt
.venv-reproduce/Scripts/python.exe -m part03_fit.ot_alignment.run
.venv-reproduce/Scripts/python.exe -m part03_fit.ot_alignment.run --extensions
.venv-reproduce/Scripts/python.exe -m pytest -q
```

根目录默认由代码位置确定，支持 `--root`、`--output-dir`、`--figures-dir`、`--dim`（默认 64）、`--skip-figures`。相对输出路径相对于仓库根目录。默认结果位于 `outputs/bonus/ot_alignment/`，图位于 `outputs/bonus/figures/ot_*.png`。绘图需本机可用的中文字体（优先 Microsoft YaHei，其次 Noto Sans SC）。重跑会覆盖本模块同名结果。

## 方法和口径

1. 验证矩阵行序、标签和描述表的 `job_link` 一致；检查行列索引、布尔缺失标记、人工 0/1 映射。
2. 主分析全局按 `summary_group_id` 保留第一条，再排除技能缺失；全量敏感性分析保留重复但同样排除技能缺失。两者的岗位需求仅统计 `classified`。
3. 共现矩阵先转 float64，再算 `X.T @ X`，去掉对角线；PPMI 做完整 SVD，技能向量为 `U sqrt(S)` 后 L2 归一化；组内技能等权平均再归一化。共用去重样本拟合的组间余弦代价 `M = 1 − cosine`。
4. 每门课对每个技能组的映射 1 算一份供给，分别归一化。四种情景为 `required`、`required_electives` 及各自的 `_no_foundation`。后缀版本仅把 mathematics、statistics 两个供给分量置零；保留这些课程对 R 等其他组的贡献，保留全部需求。
5. 每类岗位中，提到组内至少一个技能即计一次需求，跨组可多计。需求率分母是该类有效岗位数；OT 的需求份额 `b` 分母是 27 组的岗位—技能组提及总数。
6. 最小化 `sum(P*M)`，约束 `P.sum(1)=a`、`P.sum(0)=b`、`P>=0`。按需求端 `sum(P*M, axis=0)` 排序代价缺口；另报 `max(b-a,0)` 和相对过量 `max(a-b,0)`。

“选修最多能补到哪”采用**目录覆盖上限**：假设可以修完所有选修，覆盖率 `sum(b[supply_count>0])`。它不施加学分、排课和选课约束，不是最优选课方案、岗位达标率或实际学习效果。全部选修会改变供给占比，所以覆盖率提高不保证 OT 距离降低。

供给是相对结构，不是课时；PPMI 共现不等于技能可替代；余弦代价不一定满足三角不等式；基础教育价值不能用招聘提及率判断。具体结论及局限见 `outputs/bonus/ot_alignment/conclusions_zh.md`。

## 文件与动画接口

| 文件 | 用途 |
|---|---|
| `analysis.py` | 只读输入验证、PPMI、供需口径、OT 和指标 |
| `run.py` | CLI、CSV/同名说明、中文结论、输入哈希和版本 |
| `plots.py` | 四张白底 16:9、200 dpi 图：覆盖灰色、缺口 #E8710A |
| 根 `requirements.txt` / `requirements-lock.txt` | 固定 CPU 依赖 |
| `alignment_summary.csv` | 40 个情景的距离、覆盖率和求解误差 |
| `cohort_audit.csv` | 各岗位样本量、命中技能组的岗位数、需求分母 |
| `demand_by_group.csv` | 岗位需求率和归一化需求份额 |
| `supply_by_group.csv` | 各情景的课程映射次数及供给份额 |
| `gaps_by_cost.csv` | 全部技能组按需求端代价排序，附份额差 |
| `overinvestment.csv` | 供给份额大于需求份额的组，按差值排序 |
| `group_index.csv` | 动画节点的稳定顺序、名称和技能成员 |
| `group_distance_matrix.csv` | 完整 27×27 距离/代价矩阵 M |
| `transport_index.csv` | 40 个流量矩阵的相对路径、岗位和口径 |
| `transport/<cohort>/<scenario>/<category>.csv` | 完整 27×27 流量 P，每份配同名说明 |
| `run_metadata.json` | 输入 SHA-256、方法参数、依赖版本 |

每个 CSV 均配同名 `.md` 解释分母与口径。动画示例：

```python
from pathlib import Path
import pandas as pd
import numpy as np

root = Path("outputs/bonus/ot_alignment")
index = pd.read_csv(root / "transport_index.csv")
entry = index.query("cohort == 'deduplicated' and scenario == 'required' and job_category == 'Data Analyst'").iloc[0]
P = pd.read_csv(root / entry.plan_csv, index_col=0)
M = pd.read_csv(root / entry.distance_csv, index_col=0)
assert P.index.equals(M.index) and P.columns.equals(M.columns)
assert np.isclose((P.to_numpy() * M.to_numpy()).sum(), entry.ot_distance)
# 行是供给节点，列是需求节点；P 的总质量为 1，零行/列仍保留。
```

传输方案可能不唯一。动画可以展示所存的一个最优解，但不能把某条路径解释为真实课程迁移、学生人数或因果关系。

## 映射敏感性与新增课程模拟

`--extensions` 在同一次计算的固定 PPMI 几何、需求上补做两项实验，同时生成两张 16:9 图与中文总结 `robustness_and_course_zh.md`，并更新 `conclusions_zh.md`。命令仍完全离线、CPU 可运行。未加该参数时只重建基础分析；如需保留补充结论，使用带参数命令重跑。

- `experiments.py`：验证证据表与最终映射一致；medium/low 分别全置 0/1、共同全置 0/1，加原映射共七情景，覆盖四种供给和两种样本口径；所有变更只在内存副本中进行。
- `experiment_reports.py`：九组 CSV/同名口径说明、实验元数据、补充中文总结和主总结更新。
- `experiment_plots.py`：`ot_mapping_sensitivity.png`、`ot_single_course_comparison.png`，白底、灰色、#E8710A，3200×1800、200 dpi。
- 新增课程按原始课表的零供给组穷举 1–3 元组合：必修基准 15 组/575 组合，全选修基准 10 组/175 组合。每个选中组加一次供给计数，重新归一化；五类岗位各权重 1/5。每个 k 最优组合按去重样本选择，在 full 上评估同一组合；全部候选与逐类影响可审计。

三种置 1 情景与原映射相同（当前 medium/low 都为 1），不应解释为独立证据或置信区间。新增课程是本模型下的推演，不是课程设计建议；不包含课时、学分、课程容量、先修关系与真实学习效果。扩展只读取岗位与课程映射，不读取 `data/survey/`。
