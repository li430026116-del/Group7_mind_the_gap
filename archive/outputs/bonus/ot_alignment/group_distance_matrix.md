# group_distance_matrix.csv

27×27，行=供给组、列=需求组。去重且技能非缺失的全部岗位上拟合 PPMI + 64 维 SVD；无监督几何可包含 ambiguous/unclassified 岗位。组向量为成员技能向量等权均值后归一化。Mᵢⱼ = 1−cos，理论范围 [0,2]，对角线为 0；余弦代价不一定满足三角不等式。所有情景及 full 敏感性分析共用此矩阵；不是概率，没有份额分母。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
