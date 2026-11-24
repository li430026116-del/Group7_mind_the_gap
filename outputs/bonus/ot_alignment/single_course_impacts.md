# single_course_impacts.csv

去重样本选出的每个 k 最优组合对五类岗位的影响，两种样本口径均报告。ot_reduction=前−后；relative_reduction=(前−后)/前；coverage_change=后−前（份额差，乘 100 得百分点）。is_best_overall 标识跨 k 的最佳组合。固定原映射、PPMI 代价及岗位需求；这是本模型下的推演，不是课程设计建议。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
