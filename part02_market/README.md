# 02 The market · 马夕雯 · PPT P8–11

市场分析包含聚类、关联规则、技能网络、分类与离群点。安装和完整执行见[根 README](../README.md)；结果位于[02_market](../outputs/submission/02_market/)。

| 文件 | 用途 |
|---|---|
| [run_all.py](run_all.py) | 顺序执行 input、clustering、association、network、classification、outliers，再执行独立审计 |
| [run.py](run.py) | 六个阶段的正式实现，原 run_part03.py |
| [audit.py](audit.py) | 1,780 项技术核查，原 audit_part03.py |
| [clustering_deduplicated.py](clustering_deduplicated.py) | P8 去重敏感性：排除所有零向量后按描述去重，9,548 岗位 |
| [protected_inputs.json](protected_inputs.json) | 冻结输入与沙盒历史脚本名的 SHA256，不是失效的仓库路径 |
| [references/SOURCES.md](references/SOURCES.md) | 方法参考文献 |

从根目录运行市场阶段（先在同一运行目录完成 part02）：

```powershell
.venv-reproduce/Scripts/python.exe scripts/reproduce.py --stages part02 part03 deduplicated --resume
```

需要单个阶段时，在已有沙盒运行，例如：

```powershell
.venv-reproduce/Scripts/python.exe part02_market/run.py --stage network --project-root outputs/reproduction/workspace --output-root outputs/reproduction_network
```

聚类全量有效岗位为 12,069，去重为 9,548；不得混用分母。分类按重复连通组切分，并在训练折拟合词表和 IDF；标签是职位名规则生成的代理标签。第9页网络图由 run.py 的 network() 生成：正共现完整图计算 PageRank，前30个 PageRank 技能作图，展示边阈值≥200，颜色为 Louvain 组。旧 refresh_network_figure.py 只是同图的重绘入口，已删除。

P9、11 的跨部分证据见 [audit_core.py](../scripts/audit_core.py) 和[核心证据](../outputs/submission/01_data/core/core_evidence.json)。已知数字与表述差异见[逐项报告](../docs/cleanup_report.md)。
