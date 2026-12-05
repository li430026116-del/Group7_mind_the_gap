# alignment_summary.csv

每个样本口径 × 供给情景 × 岗位类一行。ot_distance = Σᵢⱼ Pᵢⱼ Mᵢⱼ（无量纲，越低越对齐）；direct_coverage = Σⱼ bⱼ 1[supply_countⱼ>0]，uncovered_demand 为其补数，均不是岗位达标率。share_deficit_total 为 Σ max(b−a,0)；max_marginal_error 为求解边际最大误差。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
