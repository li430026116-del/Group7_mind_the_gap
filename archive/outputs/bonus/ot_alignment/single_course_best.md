# single_course_best.csv

每个供给基准、恰好 k 组的最优组合，仅在 deduplicated 上选择；full 评估同一个组合，不重新选择。is_best_overall 表示也达到 1–3 组范围的最佳均值；selection_ties 是去重目标值在 1e-12 内的并列数，以组 ID 字典序固定选择；runner_up_gap 是去重同 k 的次优目标差。固定原映射、PPMI 代价及岗位需求；这是本模型下的推演，不是课程设计建议。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
