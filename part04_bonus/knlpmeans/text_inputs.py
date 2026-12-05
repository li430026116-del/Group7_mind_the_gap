"""配对文本、长度审计及保留原文位置的句子摘要。"""

from dataclasses import replace
import hashlib
import re

import numpy as np
import pandas as pd

from .algorithm import Summary
from .data import load_jobs


def text_hash(text):
    """标识实际 UTF-8 输入，不依赖进程随机哈希。"""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_paired_jobs(root):
    """先执行原技能接口断言，再按同一行集合连接只读描述。"""
    skills = load_jobs(root)
    descriptions = pd.read_csv(root / "data/processed/cleaned_jobs.csv",
                               usecols=["job_link", "job_summary"])
    if descriptions.job_link.duplicated().any():
        raise ValueError("Duplicate job_link in description source")
    aligned = descriptions.set_index("job_link").loc[skills.rows.job_link, "job_summary"]
    # 保留源文，仅统一换行；缺失描述必须在两种输入中同时剔除。
    texts = tuple(str(t).replace("\r\n", "\n").replace("\r", "\n")
                  if pd.notna(t) else "" for t in aligned)
    keep = np.array([i for i, t in enumerate(texts) if t.strip()], dtype=int)
    audit = {**skills.audit, "missing_description_excluded": len(texts) - len(keep),
             "paired_eligible_rows": len(keep),
             "description_source": "data/processed/cleaned_jobs.csv:job_summary",
             "features": "paired skills / original job_summary; no job_title column; descriptions may echo titles"}
    skills = replace(skills.take(keep), audit=audit)
    return skills, replace(skills, texts=tuple(texts[i] for i in keep))


class TextPolicy:
    """显式右截断，记录模型可见文本；哈希后端不伪造模型 token 数。"""

    def __init__(self, backend, max_length):
        self.tokenizer = getattr(getattr(backend, "model", None), "tokenizer", None)
        self.max_length = max_length
        self.cache = {}
        if self.tokenizer is not None:
            self.tokenizer.truncation_side = "right"
            if not self.tokenizer.is_fast:
                raise ValueError("A fast tokenizer with source offsets is required")

    def prepare(self, text):
        """返回有效前缀和审计记录；字符偏移针对换行统一后的原文。"""
        if text in self.cache:
            return self.cache[text]
        if self.tokenizer is None:
            effective, tokens, visible_tokens, truncated = text, None, None, False
        else:
            special = self.tokenizer.num_special_tokens_to_add(pair=False)
            budget = self.max_length - special
            if budget < 1:
                raise ValueError("No content token budget")
            encoded = self.tokenizer(text, add_special_tokens=False, truncation=False,
                                     return_offsets_mapping=True, verbose=False)
            tokens = len(encoded["input_ids"]) + special
            truncated = tokens > self.max_length
            end = encoded["offset_mapping"][budget - 1][1] if truncated else len(text)
            effective = text[:end]
            # 重编码边界子串可能改变 BPE；缩短至真正满足模型预算。
            visible_tokens = len(self.tokenizer.encode(effective, add_special_tokens=True))
            while visible_tokens > self.max_length:
                effective = effective[:-1]
                visible_tokens = len(self.tokenizer.encode(effective, add_special_tokens=True))
        if not effective.strip():
            raise ValueError("Empty effective text")
        record = {"text_sha256": text_hash(text), "effective_sha256": text_hash(effective),
                  "characters": len(text), "effective_characters": len(effective),
                  "tokens": tokens, "effective_tokens": visible_tokens, "truncated": truncated}
        self.cache[text] = (effective, record)
        return effective, record

    def fits(self, text):
        """摘要拼接必须整体处于同一模型长度预算内。"""
        if self.tokenizer is None:
            return True
        return len(self.tokenizer.encode(text, add_special_tokens=True)) <= self.max_length


def sentence_spans(text):
    """离线确定性分句，保留标题/项目符号，避免选择性清理招聘模板。"""
    start = 0
    boundaries = list(re.finditer(r"\n+|(?<=[.!?])\s+(?=[A-Z0-9])", text))
    for stop, following in [(m.start(), m.end()) for m in boundaries] + [(len(text), len(text))]:
        left, right = start, stop
        while left < right and text[left].isspace():
            left += 1
        while right > left and text[right - 1].isspace():
            right -= 1
        if right > left and re.search(r"\w", text[left:right]):
            yield left, right, text[left:right]
        start = following


class SentencePool:
    """一次编码去重句子；矩阵可由磁盘映射承载，所有聚类共用。"""

    def __init__(self, texts, encode, vector_path=None, original_texts=None):
        self.records, self.by_row, unique, lookup = [], [], [], {}
        for row, text in enumerate(texts):
            positions = []
            source = original_texts[row] if original_texts is not None else text
            for start, end, sentence in sentence_spans(source):
                # 被长度上限切断的最后半句不能冒充完整原句。
                if end > len(text):
                    continue
                if sentence not in lookup:
                    lookup[sentence] = len(unique)
                    unique.append(sentence)
                positions.append(len(self.records))
                self.records.append({"row": row, "start": start, "end": end,
                                     "text": sentence, "vector_index": lookup[sentence]})
            self.by_row.append(positions)
            if not positions:
                raise ValueError(f"No complete sentence within visible document prefix: row {row}")
        if not unique:
            raise ValueError("No sentence candidates")
        self.vectors = None
        for offset in range(0, len(unique), 256):
            batch = np.asarray(encode(unique[offset:offset + 256]), dtype=np.float32)
            norms = np.linalg.norm(batch, axis=1)
            if not np.isfinite(batch).all() or np.any(norms == 0):
                raise ValueError("Invalid sentence embeddings")
            batch /= norms[:, None]
            if self.vectors is None:
                shape = (len(unique), batch.shape[1])
                self.vectors = (np.lib.format.open_memmap(vector_path, mode="w+", dtype="float32", shape=shape)
                                if vector_path else np.empty(shape, dtype=np.float32))
            self.vectors[offset:offset + len(batch)] = batch
        if isinstance(self.vectors, np.memmap):
            self.vectors.flush()

    def extractor(self, global_positions, embeddings, policy):
        """给主样本或重复组子样本绑定局部行号，禁止越界取句。"""
        global_positions = np.asarray(global_positions)

        def extract(indices, q):
            """以当前簇文档均值排序真实句子，同岗位最多一句。"""
            center = embeddings[indices].mean(axis=0)
            norm = np.linalg.norm(center)
            if norm:
                center = center / norm
            candidates = [(local, p) for local in sorted(indices)
                          for p in self.by_row[global_positions[local]]]
            # unique text 向量只打分一次；相同得分按岗位、原文位置排序。
            vector_ids = np.array([self.records[p]["vector_index"] for _, p in candidates])
            ids, inverse = np.unique(vector_ids, return_inverse=True)
            scores = (self.vectors[ids] @ center)[inverse]
            order = np.argsort(-scores, kind="stable")
            selected, sources, spans, seen = [], [], [], set()
            for pos in order:
                local, p = candidates[pos]
                sentence = self.records[p]["text"]
                if local in sources or sentence in seen:
                    continue
                if not policy.fits(" ".join(selected + [sentence])):
                    continue
                selected.append(sentence)
                sources.append(int(local))
                spans.append((self.records[p]["start"], self.records[p]["end"]))
                seen.add(sentence)
                if len(selected) == q:
                    break
            if not selected:
                raise ValueError("No sentence fits summary budget")
            return Summary(" ".join(selected), tuple(sources), tuple(spans))

        return extract


def skill_matcher(vocabulary):
    """只统计摘要实际出现的规范技能短语，不借用来源岗位的全部技能。"""
    patterns = [re.compile(r"(?<!\w)" + re.escape(skill) + r"(?!\w)", re.IGNORECASE)
                for skill in vocabulary]
    return lambda text: np.array([bool(p.search(text)) for p in patterns])
