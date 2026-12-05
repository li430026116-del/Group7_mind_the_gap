# 未用于最终 PPT 主流程的历史材料

本目录保留旧实验以便追溯，最终运行入口和有效数字以根目录 README、`docs/slide_numbers.md`、`docs/cleanup_report.md` 为准。

- `outputs/bonus/knlpmeans/`：hash smoke、先前单输入 Qwen 等试验，不作为第 12 页配对实验的证据。正式配对实验缓存已移到 `cache/qwen/`。
- `outputs/bonus/ot_alignment/`：原始 OT 结果、映射敏感性及只在零覆盖组枚举的新课搜索。后者不等于最终 2,925 种全集搜索。
- `part04_bonus/ot_alignment/prototype.py`：早期原型，不在最终流程运行。
- `part03/provenance/`：早期运行版本；正式 Part03 使用根目录中的 `part03/run_all.py`。
- `outputs/final_quality_audit/`、`outputs/kernel_diagnostic/`、旧 PR 草稿：历史诊断和工作记录，不参与数字生成。
- `outputs/ppt_number_audit/`：本机先前审计工作目录，含原问卷临时导出，**已被 .gitignore 排除，不发布**；可复用的统计代码已提升到正式脚本，结果全部重新计算。

历史记录中的机器路径及运行版本仅用于说明当时环境；当前运行命令全部采用相对路径。
