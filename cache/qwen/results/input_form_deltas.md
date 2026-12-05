# input_form_deltas

每行多种子均值与区间，seeds_n 是非缺失配对数。

skills/descriptions 的 delta = k-NLPmeans − baseline；descriptions_minus_skills 是两种 delta 按同种子相减。每个口径、基线、指标报告全部预设种子。2,000 次种子配对 bootstrap，95% 区间仅描述固定样本初始化差异；五种子不支持强总体推断。两输入各自的嵌入/文本 TF-IDF 几何不同，不直接比较原始轮廓值；交互差同样只作描述。skill_anchor 的参考空间跨输入不变。描述含额外职责、公司与标题内容，无法把差异单独归因于长度；技能代理的抽取单元不同，其交互差不构成可读性证据。
