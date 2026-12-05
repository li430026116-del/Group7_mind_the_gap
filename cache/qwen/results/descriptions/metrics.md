# metrics

每行口径×方法×种子；sample_n 是共同轮廓样本分母，classified_n 是启发式标签分母。三方法在同一输入的两个参考空间评估；skill_anchor 为跨输入同一技能 TF-IDF 空间。摘要代理按簇等权；描述只匹配摘要中实际出现的规范技能，不能直接与技能档案的覆盖率等同。

输入：descriptions；岗位数：{'deduplicated': 9548, 'full': 12069}。与另一输入严格配对，见上级 cohorts.csv / sampling.csv。主分析按 summary_group_id 保留第一条，full 保留重复。hash/limit 仅验证流程。描述可能复述职位名，heuristic ARI/NMI 仅作污染敏感的辅助指标，不用于选择参数。
