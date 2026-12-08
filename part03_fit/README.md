# 03 The fit · 李子怿 · PPT P12–17、20

使用真实 Qwen 嵌入缓存、最优传输和匿名问卷，研究岗位需求与课程结构的关系。安装和完整 CPU 运行见[根 README](../README.md)。

| 页码 | 代码 | 发布证据 |
|---|---|---|
| P12 | [k-NLPmeans](knlpmeans/README.md)：算法、固定协议、cached.py 的 CPU 复核、可选 GPU 入口 | [缓存验证](../outputs/submission/03_fit/knlpmeans/)；[完整原 GPU 缓存](../cache/qwen/) |
| P13、14、16、17、20 | [OT](ot_alignment/README.md)：analysis.py、slide_analysis.py 的 2,925 全集与随机/重抽实验 | [OT 结果](../outputs/submission/03_fit/ot/) |
| P15 | [survey/run.py](survey/run.py)：36份问卷，主样本18，固定 seed 的四项置换检验 | [问卷结果](../outputs/submission/03_fit/survey/) |

CPU 主流程不下载模型，使用全部 cache/qwen 并核验 manifest。缓存核验并非重新拟合；原 GPU 耗时和冻结元数据保留原样。可选 GPU 环境使用根 requirements-embedding.txt，单模块旧 CLI 默认 outputs/bonus 路径继续作为可选生成目录；PPT 权威快照只在 outputs/submission/03_fit。

输入：[完整人工课程映射及证据](../data/curriculum/)、[匿名36份问卷](../inputs/survey_first36.csv)。[原预注册](../docs/survey_prediction_preregistration.md)保持原路径、原字节与历史提交；[问卷偏离](../docs/survey_deviations.md)单列说明。

可选重导出使用 `python -m part03_fit.survey.sanitize`；只读取 xlsx 前36份并按字段白名单脱敏。原始问卷不提交。OT 去重有效样本9,656，与聚类/Qwen的9,548不是同一分母。已知表述差异见[逐项报告](../docs/cleanup_report.md)。
