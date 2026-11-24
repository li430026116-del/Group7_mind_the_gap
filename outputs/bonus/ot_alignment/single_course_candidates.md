# single_course_candidates.csv

穷举每个基准零供给组中所有 1–3 元组合。group_ids 以 | 分隔；新增课对每个选中组各加 1，供给总量由 S 变成 S+k 后归一化。mean_ot 是五类岗位算术平均，各类各占 1/5；reduction=新增前−新增后，正值为改善。每类 coverage_after 的分母是该类全部组提及数。rank_in_cohort/within_k 按各样本的均值排序。固定原映射、PPMI 代价及岗位需求；这是本模型下的推演，不是课程设计建议。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
