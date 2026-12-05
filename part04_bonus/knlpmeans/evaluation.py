"""在共同参考空间、相同样本和种子上评估三种聚类。"""

from itertools import combinations

import numpy as np
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score, silhouette_score

from .algorithm import extract_summary


METHODS = ("tfidf_kmeans", "embedding_kmeans", "knlpmeans")


def describe(data, embedding, labels, q, summarizer=None, skill_selector=None):
    """为每种方法使用同一抽取器，提供来源、覆盖度及簇间区分度。"""
    counts = np.asarray(data.binary.sum(axis=0)).ravel()
    n = len(labels)
    summaries = []
    for cluster in np.unique(labels):
        indices = np.flatnonzero(labels == cluster)
        summary = (summarizer(indices, q) if summarizer else
                   extract_summary(data.texts, embedding, indices, q=q))
        selected = (skill_selector(summary.text) if skill_selector else
                    np.asarray(data.binary[list(summary.source_indices)].sum(axis=0)).ravel() > 0)
        selected_counts = np.asarray(data.binary[indices][:, selected].sum(axis=1)).ravel()
        job_counts = np.asarray(data.binary[indices].sum(axis=1)).ravel()
        inside = np.asarray(data.binary[indices].sum(axis=0)).ravel()
        outside_n = n - len(indices)
        outside = counts - inside
        # 每项技能的覆盖率相比簇外的差，按簇内岗位频率加权。
        weights = inside[selected]
        lift = inside[selected] / len(indices) - (outside[selected] / outside_n if outside_n else 0)
        summaries.append({"cluster": int(cluster), "size": len(indices), "summary": summary.text,
                          "source_row_indices": [int(data.rows.iloc[i].row_index) for i in summary.source_indices],
                          "source_spans": list(summary.source_spans),
                          "selected_skill_count": int(selected.sum()),
                          "skill_coverage": float(np.mean(selected_counts / job_counts)),
                          "skill_prevalence_difference": float(np.average(lift, weights=weights)) if weights.sum() else 0.0})
    return summaries


def quality(data, embedding, labels, sample_indices):
    """指标在固定的真实嵌入和 TF-IDF 参考空间计算，避免各自空间不公平。"""
    if len(np.unique(labels)) < 2 or len(np.unique(labels)) >= len(labels):
        raise ValueError("Quality metrics need between 2 and n-1 nonempty clusters")
    # 抽样轮廓系数在三个方法中使用同一批岗位；极小簇在抽样后可能消失。
    indices = np.asarray(sample_indices)
    sampled_labels = labels[indices]
    valid = 1 < len(np.unique(sampled_labels)) < len(indices)
    eval_mask = data.rows.classification_status.eq("classified").to_numpy()
    result = {"n": len(labels), "classified_n": int(eval_mask.sum()),
              "sample_n": len(indices), "min_cluster_size": int(np.bincount(labels).min()),
              "max_cluster_size": int(np.bincount(labels).max()),
              "silhouette_embedding_cosine": float(silhouette_score(embedding[indices], sampled_labels, metric="cosine")) if valid else None,
              "silhouette_tfidf_cosine": float(silhouette_score(data.tfidf[indices], sampled_labels, metric="cosine")) if valid else None}
    if eval_mask.sum() >= 2:
        categories = data.rows.loc[eval_mask, "job_category"].astype(str).to_numpy()
        result["heuristic_ari"] = float(adjusted_rand_score(categories, labels[eval_mask]))
        result["heuristic_nmi"] = float(normalized_mutual_info_score(categories, labels[eval_mask]))
    else:
        result.update(heuristic_ari=None, heuristic_nmi=None)
    return result


def pairwise_stability(results):
    """种子比较使用全部共同岗位；抽样比较只比较两次样本交集。"""
    pairs = []
    for a, b in combinations(results, 2):
        common, ia, ib = np.intersect1d(a["row_indices"], b["row_indices"], return_indices=True)
        valid = len(common) >= 2
        pairs.append({"first": a["id"], "second": b["id"], "overlap_n": len(common),
                      "first_clusters": len(np.unique(a["labels"][ia])),
                      "second_clusters": len(np.unique(b["labels"][ib])),
                      "ari": float(adjusted_rand_score(a["labels"][ia], b["labels"][ib])) if valid else None,
                      "nmi": float(normalized_mutual_info_score(a["labels"][ia], b["labels"][ib])) if valid else None})
    return pairs
