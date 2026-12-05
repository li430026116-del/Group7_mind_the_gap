# cohort_audit.csv

n_jobs 是需求率分母，包含没有命中这 27 组的岗位；jobs_with_group 为至少命中一组的岗位数；group_mentions 是需求份额分母，可大于岗位数。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
