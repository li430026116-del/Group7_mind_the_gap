# supply_by_group.csv

supply_count 是映射到该组的课程数；一门课可以贡献多个组。required_electives 包含目录内全部选修，不施加学分和开课限制。no_foundation 只把数学、统计两个供给分量置零，其余供给和全部需求保留。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
