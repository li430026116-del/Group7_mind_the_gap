"""只读数据与 tokenizer 预检；不加载模型权重、不计算真实嵌入。"""

import argparse
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from .data import sha256
from .paired import PROTOCOL, write_json, write_table
from .run import ROOT
from .text_inputs import load_paired_jobs, sentence_spans, TextPolicy


def main():
    """保存实际 token 截断人数和可抽取完整句子数。"""
    import json
    from transformers import AutoTokenizer

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, default=Path("outputs/bonus/knlpmeans/input_form_preflight"))
    parser.add_argument("--local-files-only", action="store_true")
    args = parser.parse_args()
    output = (args.root / args.output).resolve()
    if not output.is_relative_to((args.root / "outputs/bonus/knlpmeans").resolve()):
        raise ValueError("output must be under outputs/bonus/knlpmeans")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Output directory is not empty")
    protocol = json.loads(PROTOCOL.read_text(encoding="utf-8"))
    tokenizer = AutoTokenizer.from_pretrained(protocol["model"], revision=protocol["revision"],
                                             local_files_only=args.local_files_only, trust_remote_code=False)
    backend = SimpleNamespace(model=SimpleNamespace(tokenizer=tokenizer))
    skills, descriptions = load_paired_jobs(args.root)
    records, aggregate = [], []
    for form, jobs in (("skills", skills), ("descriptions", descriptions)):
        policy = TextPolicy(backend, protocol["max_length"])
        for row, text in zip(jobs.rows.itertuples(), jobs.texts):
            effective, audit = policy.prepare(text)
            complete = sum(end <= len(effective) for _, end, _ in sentence_spans(text))
            if form == "descriptions" and complete == 0:
                raise ValueError(f"No complete visible sentence for row {row.row_index}")
            records.append({"input_form": form, "row_index": row.row_index,
                            "summary_group_id": row.summary_group_id, "complete_visible_sentences": complete, **audit})
        frame = pd.DataFrame([r for r in records if r["input_form"] == form])
        for cohort, subset in (("full", frame), ("deduplicated", frame.drop_duplicates("summary_group_id"))):
            aggregate.append({"input_form": form, "cohort": cohort, "n": len(subset),
                              "truncated_n": int(subset.truncated.sum()), "truncated_fraction": float(subset.truncated.mean()),
                              "median_tokens": float(subset.tokens.median()), "max_tokens": int(subset.tokens.max()),
                              "median_characters": float(subset.characters.median()),
                              "min_complete_visible_sentences": int(subset.complete_visible_sentences.min())})
    output.mkdir(parents=True)
    write_table(output, "length_audit", records, "每行输入×配对岗位，tokens 含 special tokens；字符偏移针对换行统一后的原文。右截断上限 4096；不加载模型权重。")
    write_table(output, "input_statistics", aggregate, "分母 n 为同口径的配对岗位数，truncated_fraction=truncated_n/n。去重按 summary_group_id 保留原矩阵顺序第一条。技能档案被视为单个抽取单元，complete_visible_sentences 仅描述文本分句器结果。")
    write_json(output / "preflight_metadata.json", {"model": protocol["model"], "revision": protocol["revision"],
                                                   "protocol_sha256": sha256(PROTOCOL), "max_length": protocol["max_length"],
                                                   "audit": skills.audit, "real_embeddings_run": False,
                                                   "code_sha256": {p.name: sha256(p) for p in [Path(__file__), PROTOCOL.with_name("text_inputs.py")]}})
    print(pd.DataFrame(aggregate).to_string(index=False))


if __name__ == "__main__":
    main()
