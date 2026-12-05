# summaries

每行一个簇；size 是该运行中的簇岗位数，source_row_indices 是摘要抽取来源。skill_coverage 为簇内每个岗位中被摘要技能覆盖的比例的平均值；skill_prevalence_difference 为摘要技能的簇内减簇外出现率，以簇内技能频率加权。摘要为原始技能档案摘录，需人工阅读审核。

输入 12217 行，剔除缺失技能 5 行、其余词表外零向量 143 行。当前口径岗位数：{'deduplicated': 9548, 'full': 12069}。去重口径按 summary_group_id 保留第一条；全量口径保留重复。三个方法使用相同 719 技能、k、迭代数及随机种子。本次运行参数、模型和输入哈希见 run_metadata.json。

嵌入后端：sentence-transformers；hash 或 --limit 只用于离线流程验证，不能用于真实结论。
