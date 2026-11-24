# data_architect.csv

deduplicated / 必修 + 全部选修（不计数学、统计供给） / Data Architect。27×27 流量矩阵 P；行=供给组，列=需求组。单位是归一化总质量的份额，总和 1；行和等于 supply_by_group 的 a，列和等于 demand_by_group 的 b。零供给/需求组仍保留，方便动画使用固定节点；不能解释为学生人数或课时。以 ../../.. 为输出根目录，配合 group_distance_matrix.csv 计算 P*M；精确最优解可能不唯一。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
