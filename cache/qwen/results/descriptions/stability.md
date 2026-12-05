# stability

每行一对运行，分母 overlap_n；seed 与 group_subsample 两类。配对相关，不能把十对当十个独立样本。

输入：descriptions；岗位数：{'deduplicated': 9548, 'full': 12069}。与另一输入严格配对，见上级 cohorts.csv / sampling.csv。主分析按 summary_group_id 保留第一条，full 保留重复。hash/limit 仅验证流程。描述可能复述职位名，heuristic ARI/NMI 仅作污染敏感的辅助指标，不用于选择参数。
