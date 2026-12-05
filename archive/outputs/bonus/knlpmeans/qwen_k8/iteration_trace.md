# iteration_trace

每行一个更新；assignment_sse 是当轮分配到更新后质心的平方误差和，empty_repairs 是空簇修复数。摘要更新可能增加 SSE。

输入 12217 行，剔除缺失技能 5 行、其余词表外零向量 143 行。当前口径岗位数：{'deduplicated': 9548, 'full': 12069}。去重口径按 summary_group_id 保留第一条；全量口径保留重复。三个方法使用相同 719 技能、k、迭代数及随机种子。本次运行参数、模型和输入哈希见 run_metadata.json。

嵌入后端：sentence-transformers；hash 或 --limit 只用于离线流程验证，不能用于真实结论。
