"""只读加载 Part 02，验证行映射、manifest 和重复组。"""

from dataclasses import dataclass, replace
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse


INPUTS = (
    "job_skill_matrix_rows.csv", "job_skill_matrix_columns.csv",
    "job_category_labels.csv", "cleaned_jobs.csv",
    "job_skill_binary_matrix.npz", "job_skill_tfidf_matrix.npz",
)


def sha256(path: Path) -> str:
    """流式计算文件哈希，不改写输入。"""
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_inputs(root: Path) -> dict:
    """核对 Part 02 manifest；允许 Git checkout 的 CRLF/LF 差异。"""
    expected = {}
    for name in ("part02_manifest.json", "part02_completion_manifest.json"):
        manifest = json.loads((root / "outputs" / name).read_text(encoding="utf-8"))
        for item in manifest["outputs"]:
            name = item.get("path", item.get("file", "")).replace("\\", "/")
            expected[name] = item["sha256"]
    result = {}
    for name in INPUTS:
        relative = f"data/processed/{name}"
        path = root / relative
        actual = sha256(path)
        match = "exact"
        if actual != expected[relative]:
            normalized = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            if path.suffix != ".csv" or normalized != expected[relative]:
                raise ValueError(f"Part 02 manifest mismatch: {relative}")
            match = "git_line_endings_only"
        result[relative] = {"sha256": actual, "manifest_sha256": expected[relative], "match": match}
    return result


def duplicate_components(rows: pd.DataFrame) -> np.ndarray:
    """按描述组和 LinkedIn 编号的传递闭包建立抽样组，避免重复泄漏。"""
    parent = np.arange(len(rows))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for column in ("summary_group_id", "linkedin_job_id"):
        first = {}
        for i, value in enumerate(rows[column]):
            if pd.isna(value) or str(value).strip() == "":
                continue
            if value in first:
                parent[find(i)] = find(first[value])
            else:
                first[value] = i
    return np.array([find(i) for i in range(len(rows))])


@dataclass
class JobData:
    """共享特征、文本和仅用于审计/评估的元数据。"""

    rows: pd.DataFrame
    binary: sparse.csr_matrix
    tfidf: sparse.csr_matrix
    vocabulary: tuple[str, ...]
    texts: tuple[str, ...]
    audit: dict

    def take(self, indices) -> "JobData":
        """保留原始 row_index 及全量数据中的重复组身份。"""
        indices = np.asarray(indices, dtype=int)
        return replace(self, rows=self.rows.iloc[indices].reset_index(drop=True),
                       binary=self.binary[indices], tfidf=self.tfidf[indices],
                       texts=tuple(self.texts[i] for i in indices))

    def cohort(self, deduplicate: bool) -> "JobData":
        """主分析按描述组保留矩阵行顺序中的第一条。"""
        indices = np.arange(len(self.rows))
        if deduplicate:
            indices = indices[~self.rows.summary_group_id.duplicated().to_numpy()]
        return self.take(indices)


def load_jobs(root: Path) -> JobData:
    """从固定接口加载；职位名、描述和待审核同义词不进入特征。"""
    root = Path(root)
    fingerprints = verify_inputs(root)
    base = root / "data" / "processed"
    rows = pd.read_csv(base / INPUTS[0])
    columns = pd.read_csv(base / INPUTS[1])
    labels = pd.read_csv(base / INPUTS[2], usecols=["job_link", "job_category", "classification_status"])
    jobs = pd.read_csv(base / INPUTS[3], usecols=["job_link", "summary_group_id", "linkedin_job_id"],
                       dtype={"linkedin_job_id": "string"})
    binary = sparse.load_npz(base / INPUTS[4]).tocsr().astype(np.float64)
    tfidf = sparse.load_npz(base / INPUTS[5]).tocsr().astype(np.float64)
    binary.eliminate_zeros()
    tfidf.eliminate_zeros()
    n, d = binary.shape
    if tfidf.shape != (n, d) or len(rows) != n or len(columns) != d:
        raise ValueError("Matrix / mapping dimensions disagree")
    if not np.array_equal(rows.row_index, np.arange(n)) or not np.array_equal(columns.column_index, np.arange(d)):
        raise ValueError("row_index / column_index must match matrix order")
    if rows.job_link.isna().any() or rows.job_link.duplicated().any():
        raise ValueError("job_link must be nonempty and unique")
    # 先验证一一对应，再进行任何筛选；不以隐式 merge 掩盖错行。
    for table in (labels, jobs):
        if not rows.job_link.equals(table.job_link):
            raise ValueError("job_link mapping/order mismatch")
    if jobs.summary_group_id.isna().any() or jobs.summary_group_id.astype(str).str.strip().eq("").any():
        raise ValueError("summary_group_id must be present")
    if not labels.classification_status.isin(["classified", "ambiguous", "unclassified"]).all():
        raise ValueError("Unknown classification_status")
    if labels.loc[labels.classification_status.eq("classified"), "job_category"].isna().any():
        raise ValueError("Classified rows require a category")
    if columns.canonical_skill.isna().any() or columns.canonical_skill.duplicated().any():
        raise ValueError("Skill vocabulary must be nonempty and unique")
    if not np.isfinite(tfidf.data).all() or np.any(tfidf.data < 0) or not np.all(binary.data == 1):
        raise ValueError("Expected finite nonnegative TF-IDF and binary 0/1 matrices")
    if (binary.astype(bool) != tfidf.astype(bool)).nnz:
        raise ValueError("Binary and TF-IDF supports disagree")
    missing = rows.skills_missing.astype(str).str.lower().map({"true": True, "false": False})
    if missing.isna().any():
        raise ValueError("skills_missing must be boolean")
    empty = binary.getnnz(axis=1) == 0
    if np.any(missing.to_numpy() & ~empty):
        raise ValueError("Missing-skill rows must be zero")
    norms = np.asarray(tfidf.multiply(tfidf).sum(axis=1)).ravel()
    if not np.allclose(norms[~empty], 1.0):
        raise ValueError("TF-IDF must be L2 normalized")
    rows = pd.concat([rows, labels.drop(columns="job_link"), jobs.drop(columns="job_link")], axis=1)
    rows["duplicate_group"] = duplicate_components(rows)
    vocabulary = tuple(columns.canonical_skill.astype(str))
    # 对三种方法固定同一个 719 技能词表；每个技能档案是一条抽取单元。
    texts = tuple("Skills: " + "; ".join(vocabulary[j] for j in sorted(binary[i].indices)) + "."
                  for i in range(n))
    audit = {"input_rows": n, "vocabulary_size": d,
             "skills_missing_excluded": int(missing.sum()),
             "other_zero_selected_skills_excluded": int((empty & ~missing.to_numpy()).sum()),
             "eligible_rows": int((~empty).sum()), "inputs": fingerprints,
             "features": "selected canonical skills only; no job title or job summary"}
    return JobData(rows, binary, tfidf, vocabulary, texts, audit).take(np.flatnonzero(~empty))


def group_subsample(rows: pd.DataFrame, fraction: float, seed: int) -> np.ndarray:
    """按重复连通组无放回抽样；抽样比例针对组，不是行。"""
    if not 0 < fraction <= 1:
        raise ValueError("fraction must be in (0, 1]")
    groups = np.unique(rows.duplicate_group)
    count = max(1, int(np.ceil(len(groups) * fraction)))
    chosen = np.random.default_rng(seed).choice(groups, size=count, replace=False)
    return np.flatnonzero(rows.duplicate_group.isin(chosen).to_numpy())
