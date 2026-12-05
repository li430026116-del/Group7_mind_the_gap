# single_course_eligible.csv

分别以原始必修/必修加全部选修为基准，eligible 仅当 baseline_supply_count=0。必修下未覆盖的组可能已被某门选修覆盖；两个基准分别优化，不把新课累加两次。没有统计分母。固定原映射、PPMI 代价及岗位需求；这是本模型下的推演，不是课程设计建议。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
