# Source and scope register

## Project materials
- Repository: https://github.com/Mushroom1017/dm-project
- Current code and execution entry: [repository README](../../README.md). The historical GitHub URL returned HTTP 404 during anonymous verification; this does not establish whether it is private or removed. The delivered local Git history is the audit source.
- Read-only source commit: dceed40c2340366a561b3671fd844110c71972b2
- Supplied outline: STAT 4073 Project 2 工作流程与大纲：数据岗位技能挖掘(1)(2).pdf, Part03 pp4-5 and evaluation p7. Pilot numbers were not reused as results.
- Part 02 quality audit (project materials). See the Part 03 README for the limitations carried into these experiments.
- Lecture1-12 supplied PDFs: see source_documents.json for file hashes and course_alignment.csv for use.
- Raw ZIP inputs were obtained from the supplied project files and their extracted CSV SHA256 hashes matched the historical Part02 manifest. Selected matrices, row/column maps, labels and scripts were read from the repository. The original large TF-IDF NPZ was inaccessible through the connector; only the reconstructed copy is claimed here.

## Official implementation references
- K-means / clustering: https://scikit-learn.org/1.8/modules/clustering.html
- Grouped stratified splitting: https://scikit-learn.org/1.8/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html
- LOF: https://scikit-learn.org/1.8/modules/generated/sklearn.neighbors.LocalOutlierFactor.html
- Frequent patterns / rule metrics: https://rasbt.github.io/mlxtend/user_guide/frequent_patterns/association_rules/
- Apriori: https://rasbt.github.io/mlxtend/user_guide/frequent_patterns/apriori/
- FP-Growth: https://rasbt.github.io/mlxtend/user_guide/frequent_patterns/fpgrowth/
- Weighted PageRank: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.link_analysis.pagerank_alg.pagerank.html
- Louvain: https://networkx.org/documentation/stable/reference/algorithms/generated/networkx.algorithms.community.louvain.louvain_communities.html

The supplied lectures are the methodological starting point. These documentation links explain software and the explicitly identified supplementary metrics. Current stable docs may differ from the pinned installed versions; requirements.txt and the run manifests identify the executed versions.
