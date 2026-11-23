"""交替数值均值和抽取摘要质心；不假定摘要更新使 SSE 单调下降。"""

from dataclasses import dataclass

import numpy as np
from scipy import sparse
from sklearn.cluster import kmeans_plusplus
from sklearn.metrics.pairwise import euclidean_distances


@dataclass(frozen=True)
class Summary:
    """抽取文本及其在当前语料中的行索引。"""

    text: str
    source_indices: tuple[int, ...]
    source_spans: tuple[tuple[int, int], ...] = ()


def extract_summary(texts, embeddings, indices, q=5) -> Summary:
    """按簇的嵌入均值余弦相似度选 q 个完整技能档案，确定性去重。"""
    indices = np.asarray(indices, dtype=int)
    if len(indices) == 0 or q < 1:
        raise ValueError("Summary requires a nonempty cluster and q >= 1")
    center = np.asarray(embeddings[indices].mean(axis=0)).ravel()
    norm = np.linalg.norm(center)
    scores = embeddings[indices] @ center / norm if norm else np.zeros(len(indices))
    # 并列时按原始输入顺序取舍，不靠 Python 哈希或随机状态。
    order = np.lexsort((indices, -scores))
    chosen, seen = [], set()
    for position in order:
        i = int(indices[position])
        if texts[i] not in seen:
            chosen.append(i)
            seen.add(texts[i])
        if len(chosen) == q:
            break
    return Summary(" ".join(texts[i] for i in chosen), tuple(chosen))


def means(x, labels, k):
    """普通欧氏 K-means 均值；不将数值质心重新归一化。"""
    return np.vstack([np.asarray(x[labels == c].mean(axis=0)).ravel() for c in range(k)])


def assign(x, centers):
    """最近质心分配；空簇从非单例簇中抽取最远点，避免 NaN。"""
    centers = centers.copy()
    distances = euclidean_distances(x, centers, squared=True)
    labels = distances.argmin(axis=1)
    counts = np.bincount(labels, minlength=len(centers))
    errors = distances[np.arange(x.shape[0]), labels]
    repairs = 0
    for c in np.flatnonzero(counts == 0):
        candidates = np.flatnonzero(counts[labels] > 1)
        i = candidates[np.argmax(errors[candidates])]
        counts[labels[i]] -= 1
        labels[i] = c
        counts[c] += 1
        centers[c] = x[i].toarray().ravel() if sparse.issparse(x) else x[i]
        errors[i] = 0
        repairs += 1
    return labels, centers, float(errors.sum()), repairs


@dataclass
class FitResult:
    """最终划分、实际分配用质心及可审计的摘要更新轨迹。"""

    labels: np.ndarray
    centers: np.ndarray
    trace: list[dict]
    summary_history: list[dict]


def fit(x, k, seed=42, iterations=120, summary_every=0, texts=None, encoder=None, q=5,
        summarizer=None):
    """同一 Lloyd 循环支持普通 K-means 和周期性 summary-as-centroid。"""
    if x.ndim != 2 or x.shape[1] < 1 or not 1 <= k <= x.shape[0]:
        raise ValueError("Expected a nonempty matrix and 1 <= k <= n")
    values = x.data if sparse.issparse(x) else x
    if not np.isfinite(values).all() or iterations < 1 or summary_every < 0 or q < 1:
        raise ValueError("Invalid fit inputs")
    if summary_every and (texts is None or len(texts) != x.shape[0] or encoder is None or sparse.issparse(x)):
        raise ValueError("Summary updates require dense document embeddings, texts and encoder")
    centers, _ = kmeans_plusplus(x, n_clusters=k, random_state=seed)
    labels, centers, _, _ = assign(x, centers)
    trace, history = [], []
    # 固定更新预算：不因提前收敛跳过未来摘要；最后一轮保留数值更新。
    for step in range(1, iterations + 1):
        use_summary = bool(summary_every and step % summary_every == 0 and step < iterations)
        if use_summary:
            summaries = [(summarizer(np.flatnonzero(labels == c), q) if summarizer else
                          extract_summary(texts, x, np.flatnonzero(labels == c), q)) for c in range(k)]
            centers = encoder.encode([s.text for s in summaries])
            if centers.shape != (k, x.shape[1]):
                raise ValueError("Summary embeddings must match document dimensions")
            history.extend({"step": step, "cluster": c, "text": s.text,
                            "source_indices": list(s.source_indices),
                            "source_spans": list(s.source_spans)} for c, s in enumerate(summaries))
        else:
            centers = means(x, labels, k)
        previous = labels
        labels, centers, loss, repairs = assign(x, centers)
        trace.append({"step": step, "update": "summary" if use_summary else "mean",
                      "assignment_sse": loss, "changed_rows": int((labels != previous).sum()),
                      "empty_repairs": repairs})
    return FitResult(labels, centers, trace, history)
