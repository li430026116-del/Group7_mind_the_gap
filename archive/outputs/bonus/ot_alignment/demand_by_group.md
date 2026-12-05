# demand_by_group.csv

每个样本口径、岗位类、技能组一行；同一岗位在同一组最多计一次，可同时计入多个组。demand_rate = jobs_mentioning_group / n_jobs；demand_share = 组提及次数 / 全部组提及次数。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
