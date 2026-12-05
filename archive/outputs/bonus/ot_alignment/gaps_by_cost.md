# gaps_by_cost.csv

保留全部 27 组，按每个情景的 incoming_transport_cost = Σᵢ Pᵢⱼ Mᵢⱼ 降序；cost_share 分母是该情景的总 OT 代价。share_deficit = max(b−a,0)，share_excess = max(a−b,0)。平衡 OT 满足全部需求，故这里的代价缺口不是未满足需求量；代价也不保证仅发生在份额不足的组上。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
