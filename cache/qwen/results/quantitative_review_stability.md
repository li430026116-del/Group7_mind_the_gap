# quantitative_review_stability

每行一个输入、口径、扰动类型和量；delta=knlpmeans-embedding_kmeans平均ARI差。五次运行形成十个相关配对。删去一次运行及其全部相关配对，SE=sqrt(4/5*sum((删一均值-删一均值平均)^2))；95%近似区间=总体配对均值±t(4,0.975)*SE。小样本jackknife-t不稳定，不是总体保证；leave_one_run_out为敏感性范围而非置信区间。不将十对作独立观测bootstrap。
