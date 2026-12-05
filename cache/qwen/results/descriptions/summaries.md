# summaries

每行最终簇；size 为簇人数。source_row_indices 与 source_spans 一一对应；描述 span 是换行统一后原文的 [start,end) 字符偏移。技能档案 span 为空。描述每岗位最多一句，重复句去重，预算可能少于五句。

输入：descriptions；岗位数：{'deduplicated': 9548, 'full': 12069}。与另一输入严格配对，见上级 cohorts.csv / sampling.csv。主分析按 summary_group_id 保留第一条，full 保留重复。hash/limit 仅验证流程。描述可能复述职位名，heuristic ARI/NMI 仅作污染敏感的辅助指标，不用于选择参数。
