# Qwen3 嵌入与配对实验的离线缓存

模型 `Qwen/Qwen3-Embedding-0.6B`，固定 revision
`97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`。原实验代码来自 `04aa8de` 及其父提交，协议原文见 `part04_bonus/knlpmeans/input_form_protocol.json`。

`skills/`、`descriptions/` 存放原始 float64 文档向量的无损 npz 分片（每片最多 1,000 行）、原矩阵行号、原 npy SHA256。`results/` 保存两个输入、两种样本口径、五种子、三方法的簇分配、摘要、轮廓抽样、运行记录和耗时。

`manifest.json` 校验全部缓存；不包含模型权重，不需要下载或 GPU。CPU 主流程重算匈牙利匹配、轮廓系数和时间比，不将历史拟合时间冒充本次 CPU 测时，也不声称重新拟合了 k-NLPmeans。

分片不改动向量精度。当前缓存元数据中的根路径归一化为 `.`；原始元数据可从原提交取得。原 GPU 生成的 `artifact_manifest.json` 描述当时的完整 artifacts；当前发布缓存以本目录 `manifest.json` 为准。
