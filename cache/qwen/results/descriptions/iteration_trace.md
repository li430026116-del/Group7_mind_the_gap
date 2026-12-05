# iteration_trace

每行一个更新；run_kind 区分主运行和组子样本；assignment_sse 非单调，最后一轮均值更新。

输入：descriptions；岗位数：{'deduplicated': 9548, 'full': 12069}。与另一输入严格配对，见上级 cohorts.csv / sampling.csv。主分析按 summary_group_id 保留第一条，full 保留重复。hash/limit 仅验证流程。描述可能复述职位名，heuristic ARI/NMI 仅作污染敏感的辅助指标，不用于选择参数。
