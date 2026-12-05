# subsample_assignments

每行重复组子抽样中的一个岗位；seed 是组抽样种子，算法初始化固定 42。可独立重算交集稳定性。

输入：descriptions；岗位数：{'deduplicated': 9548, 'full': 12069}。与另一输入严格配对，见上级 cohorts.csv / sampling.csv。主分析按 summary_group_id 保留第一条，full 保留重复。hash/limit 仅验证流程。描述可能复述职位名，heuristic ARI/NMI 仅作污染敏感的辅助指标，不用于选择参数。
