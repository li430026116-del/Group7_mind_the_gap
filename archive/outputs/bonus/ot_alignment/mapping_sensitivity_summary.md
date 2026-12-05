# mapping_sensitivity_summary.csv

固定主分析 PPMI 距离矩阵及岗位需求，只改变内存中的课程映射；原始课程文件不改写。七种映射 × 四种供给 × 两种样本 × 五类岗位。distance_rank 按 OT 从近到远（1 最近）；覆盖率为 Σ b[供给>0]，不是岗位达标率。

共同口径：仅 classified 岗位；deduplicated 按 summary_group_id 全局保留第一条，full 保留重复；二者均排除 skills_missing。27 组的顺序来自 skill_groups.csv。需求率分母为该类有效岗位数；OT 需求份额分母为该类所有岗位—技能组提及次数之和。供给份额分母为该情景课程—技能组映射次数之和。
