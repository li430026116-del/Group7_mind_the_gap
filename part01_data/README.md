# 01 The data · 王光超 · PPT P3–6

从原始岗位表整合与清理数据，构建 719 技能的二值和 TF-IDF 表示。统一安装与运行见[根 README](../README.md)。

| 实现 | 用途 |
|---|---|
| [prepare.py](prepare.py) | 原 prepare_part02.py：岗位整合、清理与初步特征 |
| [standardize.py](standardize.py) | 原 complete_part02.py：技能标准化、阈值筛选、矩阵与标签 |
| [audit_core.py](../scripts/audit_core.py) | P3–6 的独立数字复算；同时支持 P9、11 |

两份清洗脚本迁移时保持原字节。主入口将它们复制到运行沙盒的历史 scripts 文件名，再运行；不要直接在仓库根对这两份脚本使用覆盖参数。data/raw、data/processed 及原 manifest 均保持只读。

查看[发布证据](../outputs/submission/01_data/core/)、[数据清理报告](../outputs/data_cleaning_report.md)、[特征准备报告](../outputs/feature_preparation_report.md)、[EDA 报告](../outputs/eda_report.md)、[质量控制](../outputs/part02_quality_control.md)和[数据图](../outputs/figures/)。

冻结输入：[原始数据](../data/raw/)、[完整处理结果](../data/processed/)、[第一阶段 manifest](../outputs/part02_manifest.json)、[标准化 manifest](../outputs/part02_completion_manifest.json)。
