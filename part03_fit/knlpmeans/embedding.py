"""可替换的本地嵌入后端；离线测试不导入 torch 或下载模型。"""

from typing import Protocol, Sequence

import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer


DEFAULT_MODEL = "Qwen/Qwen3-Embedding-0.6B"


class Encoder(Protocol):
    """自定义嵌入只需提供同一配置的文档/摘要 encode 接口。"""

    def encode(self, texts: Sequence[str]) -> np.ndarray:
        """返回有限、非零的 (n_texts, dimension) 向量。"""
        ...


class HashEncoder:
    """仅用于离线流程验证的哈希特征，不能代表真实模型效果。"""

    def __init__(self, dimension: int = 384):
        self.vectorizer = HashingVectorizer(n_features=dimension, alternate_sign=False, norm="l2")
        self.metadata = {"backend": "hash", "dimension": dimension, "smoke_only": True}

    def encode(self, texts):
        """无需下载词表或拟合的确定性编码。"""
        return self.vectorizer.transform(texts).toarray()


class SentenceTransformerEncoder:
    """本地 SentenceTransformers 模型；默认 Qwen3，不调用生成 API。"""

    def __init__(self, model=DEFAULT_MODEL, device=None, batch_size=16,
                 revision=None, local_files_only=False, max_length=4096, prompt=""):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(model, device=device, revision=revision,
                                         local_files_only=local_files_only, trust_remote_code=False)
        self.model.max_seq_length = max_length
        self.batch_size = batch_size
        self.prompt = prompt
        config = getattr(getattr(self.model[0], "auto_model", None), "config", None)
        self.metadata = {"backend": "sentence-transformers", "model": model, "revision": revision,
                         "resolved_revision": getattr(config, "_commit_hash", None),
                         "device": str(self.model.device), "batch_size": batch_size,
                         "max_length": max_length, "prompt": prompt, "smoke_only": False}

    def encode(self, texts):
        """文档和摘要应用完全相同的 prompt、长度限制及归一化。"""
        return self.model.encode(list(texts), batch_size=self.batch_size,
                                 prompt=self.prompt, normalize_embeddings=True,
                                 convert_to_numpy=True, show_progress_bar=False)


class MemoizedEncoder:
    """内存中复用重复文本；不在仓库保存模型权重或嵌入缓存。"""

    def __init__(self, backend: Encoder):
        self.backend = backend
        self.cache = {}
        self.dimension = None
        self.encoded_texts = 0
        self.requests = 0

    def encode(self, texts):
        """验证替换后端的形状、有限性和维数，并统一 L2 归一化。"""
        texts = list(texts)
        if not texts or any(not text.strip() for text in texts):
            raise ValueError("Expected nonempty texts")
        self.requests += len(texts)
        unseen = list(dict.fromkeys(text for text in texts if text not in self.cache))
        if unseen:
            vectors = np.asarray(self.backend.encode(unseen), dtype=np.float64)
            if vectors.ndim != 2 or vectors.shape[0] != len(unseen) or vectors.shape[1] == 0:
                raise ValueError("Invalid embedding shape")
            if self.dimension is not None and vectors.shape[1] != self.dimension:
                raise ValueError("Embedding dimension changed")
            norms = np.linalg.norm(vectors, axis=1)
            if not np.isfinite(vectors).all() or np.any(norms == 0):
                raise ValueError("Embeddings must be finite and nonzero")
            vectors = vectors / norms[:, None]
            self.dimension = vectors.shape[1]
            self.cache.update(zip(unseen, vectors))
            self.encoded_texts += len(unseen)
        return np.vstack([self.cache[text] for text in texts])
