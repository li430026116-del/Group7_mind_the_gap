"""Independent read-only audit of Part 02; writes new audit files here only.

Does not import/execute either preparation script. Does not write any CSV/NPZ
outside this directory. Refuses to overwrite previously generated audit results.
"""
from __future__ import annotations

import ast
from collections import Counter
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import sys

import numpy as np
import pandas as pd
from PIL import Image
from scipy import sparse
from sklearn.feature_extraction.text import TfidfTransformer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DATA = ROOT / "data/processed"
OUT = ROOT / "outputs"
OUTPUT_NAMES = [
    "file_integrity_audit.csv", "selected_skills_quality_audit.csv", "skill_quality_category_summary.csv",
    "tfidf_idf_comparison.csv", "tfidf_row_comparison.csv", "tfidf_comparison_summary.json",
    "job_category_quality_audit.csv", "job_category_review_samples.csv", "job_category_reason_summary.csv",
    "part02_final_quality_audit.md", "audit_evidence_manifest.json",
]


def digest(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(name):
    return pd.read_csv(DATA / (name + ".csv"), dtype="string", keep_default_na=False)


def write_csv(name, frame):
    frame.to_csv(HERE / name, index=False, encoding="utf-8-sig", lineterminator="\n")


def short(v, length=160):
    if pd.isna(v): return ""
    s = re.sub(r"\s+", " ", str(v))
    return s if len(s) <= length else s[:length - 3] + "..."


def table(frame, limit=None):
    f = frame if limit is None else frame.head(limit)
    def cell(v): return short(v).replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
    return "\n".join(["| " + " | ".join(map(cell, f.columns)) + " |", "| " + " | ".join(["---"] * len(f.columns)) + " |"] +
                     ["| " + " | ".join(map(cell, row)) + " |" for row in f.itertuples(index=False, name=None)])


def main():
    if Path(sys.executable).resolve() != (ROOT / ".venv/Scripts/python.exe").resolve() or sys.version_info[:3] != (3, 12, 7):
        raise RuntimeError("Use this project's existing .venv Python 3.12.7")
    existing = [name for name in OUTPUT_NAMES if (HERE / name).exists()]
    if existing:
        raise RuntimeError("Audit outputs already exist; no overwrite permitted: " + ", ".join(existing))

    manifest_path = OUT / "part02_completion_manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    original = json.loads((OUT / "part02_manifest.json").read_text(encoding="utf-8"))
    # Read regex definitions as data via AST, never import the production script.
    source = (ROOT / manifest["script"]).read_text(encoding="utf-8")
    rules_from_source = None
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "TITLE_RULES" for t in node.targets):
            rules_from_source = ast.literal_eval(node.value)
    failures = []
    validations = []
    def check(name, value):
        (validations if bool(value) else failures).append(name)
    check("Source TITLE_RULES matches completion manifest", rules_from_source == manifest["category_regex_rules"])

    expected = dict(manifest["protected_input_hashes"])
    expected.update({e["path"]: e["sha256"] for e in manifest["outputs"]})
    expected[manifest["script"]] = manifest["script_sha256"]
    # The completion manifest cannot contain its own hash. Capture a read-only baseline.
    watched = {p: digest(ROOT / p) for p in expected if (ROOT / p).is_file()}
    watched[str(manifest_path.relative_to(ROOT))] = digest(manifest_path)
    dimensions = {e["path"]: e for e in manifest["outputs"]}
    dimensions.update({e["file"]: e for e in original["outputs"]})
    for name, shape in {"job_postings": (12217, 15), "job_skills": (12217, 2), "job_summary": (12217, 2)}.items():
        dimensions[str(Path("data/raw") / (name + ".csv"))] = {"rows": shape[0], "columns": shape[1]}
    integrity = []
    for relative, wanted in expected.items():
        p = ROOT / relative
        item = {"path": str(p.resolve()), "exists": p.is_file(), "expected_sha256": wanted,
                "actual_sha256": digest(p) if p.is_file() else "", "sha256_match": False,
                "expected_rows": "", "expected_columns": "", "actual_rows": "", "actual_columns": "",
                "expected_nnz": "", "actual_nnz": "", "structure_status": "not_applicable", "read_error": ""}
        item["sha256_match"] = item["actual_sha256"] == wanted
        check("File exists and SHA matches: " + relative, item["exists"] and item["sha256_match"])
        spec = dimensions.get(relative, {})
        if p.is_file():
            try:
                if p.suffix == ".csv":
                    f = pd.read_csv(p, dtype="string", keep_default_na=False)
                    item.update(expected_rows=spec.get("rows", ""), expected_columns=spec.get("columns", ""), actual_rows=len(f), actual_columns=len(f.columns))
                    ok = not spec or f.shape == (spec["rows"], spec["columns"])
                    item["structure_status"] = "PASS" if ok else "FAIL"
                    check("CSV dimensions: " + relative, ok)
                elif p.suffix == ".npz":
                    matrix = sparse.load_npz(p)
                    item.update(expected_rows=spec["shape"][0], expected_columns=spec["shape"][1], actual_rows=matrix.shape[0], actual_columns=matrix.shape[1], expected_nnz=spec["nnz"], actual_nnz=matrix.nnz)
                    ok = list(matrix.shape) == spec["shape"] and matrix.nnz == spec["nnz"]
                    item["structure_status"] = "PASS" if ok else "FAIL"
                    check("NPZ dimensions/nonzeros: " + relative, ok)
                elif p.suffix == ".png":
                    with Image.open(p) as im: im.verify()
                    with Image.open(p) as im: im.load()
                    item["structure_status"] = "PASS"
            except Exception as e:
                item["read_error"] = str(e);item["structure_status"] = "FAIL"
                failures.append("Read failure: " + relative)
        integrity.append(item)
    integrity = pd.DataFrame(integrity)
    write_csv("file_integrity_audit.csv", integrity)
    print("Manifest integrity checked:", len(integrity), "files; failures:", len(failures), flush=True)

    selected = read("selected_skill_frequency")
    tx = read("cleaned_skill_transactions")
    jobs = read("cleaned_jobs")
    rows = read("job_skill_matrix_rows")
    cols = read("job_skill_matrix_columns")
    labels = read("job_category_labels")
    b = sparse.load_npz(DATA / "job_skill_binary_matrix.npz").tocsr()
    stored = sparse.load_npz(DATA / "job_skill_tfidf_matrix.npz").tocsr()
    check("719 selected labels are unique", len(selected) == 719 and selected.canonical_skill.is_unique)
    check("Unique row keys in matching order", rows.job_link.is_unique and rows.job_link.tolist() == jobs.job_link.tolist() == labels.job_link.tolist())
    check("Stored matrix is binary with canonical CSR structure", b.has_canonical_format and np.all(b.data == 1))
    count_by_skill = tx.groupby("canonical_skill").job_link.nunique()
    check("Selected distinct-job counts recompute exactly", all(count_by_skill[s] == int(c) for s, c in selected[["canonical_skill", "distinct_job_count"]].itertuples(index=False, name=None)))
    check("Selected vocabulary matches >=50 condition", set(selected.canonical_skill) == set(count_by_skill[count_by_skill >= 50].index))
    flags = tx.groupby("canonical_skill").review_flags.agg(lambda x: ";".join(sorted({part for v in x for part in v.split(";") if part})))
    example_links = tx.groupby("canonical_skill").job_link.first()
    title_lookup = jobs.set_index("job_link").job_title.to_dict()
    summary_lookup = jobs.set_index("job_link").job_summary.to_dict()

    # Audit taxonomy: advice only, no deletion, new mapping, or reassignment.
    degree = {"bachelor's degree", "bachelor's degree in computer science", "master's degree", "high school diploma", "phd"}
    benefit = {"401(k)", "health insurance", "life insurance", "benefits", "dental", "equity", "vision"}
    eligibility = {"us citizenship", "u.s. citizenship", "ts/sci clearance", "secret clearance", "security clearance"}
    conditions = {"remote work", "travel", "lifting", "fastpaced environment"}
    role_names = {"data architect", "data analyst", "data engineer", "medical technologist", "medical laboratory technician", "medical laboratory scientist"}
    category_zh = {
        "education_requirement": "学历要求", "experience_requirement": "经验要求",
        "numeric_year_requirement": "明确年限要求", "benefit_or_domain_ambiguous": "福利/领域词义不明确",
        "eligibility_or_clearance": "国籍/准入/安全许可", "sentence_like_soft_skill": "句子式能力要求",
        "long_description": "超过100字符描述", "potentially_invalid_token": "潜在无效词元",
        "recruitment_boilerplate": "招聘套话", "location_artifact": "地点残留",
        "work_condition": "工作条件", "role_label_not_atomic_skill": "岗位名而非原子技能",
    }
    skill_records = []
    for s, c in selected[["canonical_skill", "distinct_job_count"]].itertuples(index=False, name=None):
        categories = [];reasons = []
        if s in degree:
            categories.append("education_requirement");reasons.append("学历或学位条件，不是可直接对齐课程能力的技能")
        if re.search(r"\bexperience\b", s):
            categories.append("experience_requirement");reasons.append("经验背景要求；需区分经验资历与具体技能")
        if re.search(r"\b\d+\+?\s*(?:years?|yrs?)\b", s): categories.append("numeric_year_requirement")
        if s in benefit:
            categories.append("benefit_or_domain_ambiguous");reasons.append("可能为福利待遇，也可能为业务领域知识/普通词；必须查原文")
        if s in eligibility:
            categories.append("eligibility_or_clearance");reasons.append("国籍或安全许可条件，建议与技能分开建模")
        if s.startswith("ability to ") or len(s.split()) >= 12:
            categories.append("sentence_like_soft_skill");reasons.append("句子式表达可能仍是真实软技能，不能仅按句式删除")
        if len(s) > 100: categories.append("long_description");reasons.append("描述过长，需拆解/核实")
        if s.isnumeric() or not any(ch.isalnum() for ch in s): categories.append("potentially_invalid_token")
        if s == "equal opportunity employer": categories.append("recruitment_boilerplate");reasons.append("雇主平等机会声明，不是候选人技能")
        if s == "nycbased": categories.append("location_artifact");reasons.append("工作地点/地理条件残留")
        if s in conditions: categories.append("work_condition");reasons.append("工作方式、出差或体力条件；可作为独立属性，不应无差别当作技术技能")
        if s in role_names: categories.append("role_label_not_atomic_skill");reasons.append("职业标签，需确认是否能作为技能概念而非岗位名称")
        previous = flags.get(s, "")
        false_positive = s == "master data management" and "education_or_eligibility" in previous
        if false_positive:
            reasons.append("原学历规则匹配了 master 一词；这里是主数据管理，原标记是误报，建议保留该技能")
        high_priority = any(x in categories for x in ["education_requirement", "eligibility_or_clearance", "recruitment_boilerplate", "location_artifact"])
        recommendation = ("人工确认后从技能矩阵隔离或移入非技能属性；本次不修改" if high_priority else
                          "人工核对岗位摘要，决定保留、重命名或单列；本次不修改" if categories else
                          "建议纠正旧审核标记并保留该技能；本次不修改" if false_positive else
                          "本轮筛查未发现特定问题；不等同于已人工认证")
        link = example_links[s]
        skill_records.append({"canonical_skill": s, "distinct_job_count": int(c), "percent_all_jobs": int(c)/len(jobs)*100,
                              "existing_review_flags": previous, "audit_categories": ";".join(categories),
                              "manual_review_required": bool(categories) or false_positive,
                              "existing_flag_false_positive": false_positive,
                              "priority": "high" if high_priority else "medium" if categories else "flag_correction" if false_positive else "not_flagged",
                              "reason": "；".join(reasons), "recommendation": recommendation,
                              "example_job_link": link, "example_job_title": title_lookup[link]})
    skills = pd.DataFrame(skill_records)
    skill_summary = []
    for key, chinese in category_zh.items():
        subset = skills.loc[skills.audit_categories.str.split(";").map(lambda a: key in a)]
        names = set(subset.canonical_skill)
        supporting = tx.loc[tx.canonical_skill.isin(names)]
        skill_summary.append({"category": key, "category_zh": chinese, "skill_labels": len(subset),
                              "distinct_jobs_affected": int(supporting.job_link.nunique()), "job_skill_pairs": len(supporting)})
    skill_summary = pd.DataFrame(skill_summary)
    write_csv("selected_skills_quality_audit.csv", skills)
    write_csv("skill_quality_category_summary.csv", skill_summary)

    # Same 719 columns and DF; only change which rows contribute to corpus N.
    unknown = rows.skills_missing.str.lower().eq("true").to_numpy()
    check("Missing-source mask agrees with original skill fields", np.array_equal(unknown, jobs.job_skills.eq("").to_numpy()))
    check("Five missing-source rows and zero selected entries", unknown.sum() == 5 and b[unknown].nnz == 0)
    full_transformer = TfidfTransformer(norm="l2", smooth_idf=True, use_idf=True, sublinear_tf=False)
    known_transformer = TfidfTransformer(norm="l2", smooth_idf=True, use_idf=True, sublinear_tf=False)
    full = full_transformer.fit_transform(b).tocsr()
    known_transformer.fit(b[~unknown])
    alternative = known_transformer.transform(b).tocsr()
    difference_stored = stored - full
    stored_error = 0.0 if difference_stored.nnz == 0 else float(np.max(np.abs(difference_stored.data)))
    check("Stored TF-IDF agrees with independently refitted full corpus", stored_error < 1e-12)
    check("Stored IDF agrees with full-corpus formula", np.allclose(cols.idf.astype(float), full_transformer.idf_, atol=1e-12, rtol=0))
    df_all = np.asarray(b.sum(axis=0)).ravel()
    df_known = np.asarray(b[~unknown].sum(axis=0)).ravel()
    check("Both IDF scenarios have identical per-skill DF", np.array_equal(df_all, df_known))
    expected_delta = float(np.log((1+b.shape[0])/(1+int((~unknown).sum()))))
    idf_delta = full_transformer.idf_ - known_transformer.idf_
    check("IDF difference is the expected constant", np.allclose(idf_delta, expected_delta, rtol=0, atol=1e-12))
    idf_comparison = pd.DataFrame({"column_index": cols.column_index.astype(int), "canonical_skill": cols.canonical_skill,
                                   "distinct_job_count": df_all, "idf_N12217": full_transformer.idf_,
                                   "idf_N12212": known_transformer.idf_, "idf_delta_all_minus_known": idf_delta,
                                   "relative_idf_increase_percent": idf_delta/known_transformer.idf_*100})
    full.sort_indices();alternative.sort_indices()
    check("TF-IDF scenarios preserve identical sparse support", np.array_equal(full.indptr, alternative.indptr) and np.array_equal(full.indices, alternative.indices))
    delta = (full - alternative).tocsr()
    absolute = abs(delta)
    max_row_delta = absolute.max(axis=1).toarray().ravel()
    row_l2 = np.sqrt(np.asarray(delta.multiply(delta).sum(axis=1)).ravel())
    norm_all = np.sqrt(np.asarray(full.multiply(full).sum(axis=1)).ravel())
    norm_known = np.sqrt(np.asarray(alternative.multiply(alternative).sum(axis=1)).ravel())
    dot = np.asarray(full.multiply(alternative).sum(axis=1)).ravel()
    nonzero = norm_all > 0
    cosine = np.full(b.shape[0], np.nan)
    cosine[nonzero] = np.clip(dot[nonzero]/(norm_all[nonzero]*norm_known[nonzero]), -1, 1)
    check("Alternative nonzero rows have L2 norm one", np.allclose(norm_known[nonzero], 1, atol=1e-12, rtol=0))
    top_change = []
    for i in range(b.shape[0]):
        start, end = full.indptr[i:i+2]
        if end == start: top_change.append(False);continue
        top_change.append(full.indices[start+np.argmax(full.data[start:end])] != alternative.indices[start+np.argmax(alternative.data[start:end])])
    row_compare = pd.DataFrame({"row_index": rows.row_index.astype(int), "job_link": rows.job_link,
                                "skills_missing": unknown, "selected_skill_count": b.getnnz(axis=1),
                                "max_absolute_weight_delta": max_row_delta, "l2_weight_delta": row_l2,
                                "cosine_similarity": cosine, "top_weighted_skill_changed": top_change})
    zero_count = int((~nonzero).sum())
    tfidf_stats = {"N_all": b.shape[0], "N_known": int((~unknown).sum()), "missing_source_rows": int(unknown.sum()),
                   "matrix_shape": list(b.shape), "nonzeros": b.nnz, "zero_rows": zero_count,
                   "known_zero_rows_retained_in_fit": int((~nonzero & ~unknown).sum()),
                   "constant_idf_delta_all_minus_known": expected_delta,
                   "max_relative_idf_increase_percent": float(idf_comparison.relative_idf_increase_percent.max()),
                   "min_relative_idf_increase_percent": float(idf_comparison.relative_idf_increase_percent.min()),
                   "max_absolute_weight_delta": float(max_row_delta.max()),
                   "mean_absolute_weight_delta_nonzero_entries": float(np.abs(full.data-alternative.data).mean()),
                   "max_relative_weight_change_percent": float((np.abs(full.data-alternative.data)/alternative.data*100).max()),
                   "max_row_l2_delta": float(row_l2.max()), "min_nonzero_row_cosine_similarity": float(np.nanmin(cosine)),
                   "rows_with_weight_delta_over_1e_12": int((max_row_delta>1e-12).sum()),
                   "top_weighted_skill_changes": int(sum(top_change)), "stored_full_reconstruction_max_error": stored_error,
                   "method": "Fixed 719-column vocabulary. Compare smoothed IDF and L2 weights fitted on all rows vs only known-source rows; both transform all rows.",
                   "recommendation": "For a future approved descriptive revision fit IDF on 12212 known-source rows; keep 143 observed zero-selected rows. Preserve missing-source mask. For supervised Part03 fit vocabulary/DF/IDF on training data only. Existing matrix unchanged."}
    write_csv("tfidf_idf_comparison.csv", idf_comparison)
    write_csv("tfidf_row_comparison.csv", row_compare)
    (HERE / "tfidf_comparison_summary.json").write_text(json.dumps(tfidf_stats, indent=2) + "\n", encoding="utf-8")
    print("Skill audit and two in-memory TF-IDF comparisons finished.", flush=True)

    compiled = {cat: [re.compile(p, re.I) for p in patterns] for cat, patterns in manifest["category_regex_rules"].items()}
    # Closer phrase is a review screen, not a replacement labeler or gold standard.
    direct_ml = re.compile(r"\b(?:machine[\s-]+learning|ml|mlops|deep[\s-]+learning|artificial[\s-]+intelligence|ai)(?:[\s/-]+(?:software|platform|infrastructure|systems?|research|operations|deployment))*[\s/-]+engineer(?:s|ing)?\b", re.I)
    context_ml = re.compile(manifest["category_regex_rules"]["ML Engineer"][0], re.I)
    reasons_zh = {
        "ml_keyword_distant_from_engineer": "ML语境与工程师词分散，缺少紧邻角色短语",
        "ai_only_context": "仅AI缩写触发语境，需查是否只是产品/公司背景",
        "adjacent_engineering_scope": "硬件/编译器/控制/云等相邻工程职责",
        "managerial_role": "管理职责与工程岗位口径可能不同",
        "title_encoding_artifact": "标题有HTML实体或编码残留",
        "multiple_category_rules": "多角色规则同时匹配",
        "data_engineering_architect_overlap": "Data Engineering与Architect规则重叠",
        "ml_context_creates_cross_category_overlap": "AI/ML上下文触发额外交叉分类",
        "noncontiguous_data_role_phrase": "Data和岗位词不相邻，直接短语规则可能漏检",
        "ml_context_without_engineer": "ML科学家/研究/管理等角色不满足工程师条件",
        "mls_abbreviation_requires_context": "MLS含义不确定：医学检验或其他缩写",
        "outside_five_role_scope": "属于较广数据相关/行业岗位，不一定应归五类",
    }
    category_rows = []
    for row in labels.itertuples(index=False):
        title = re.sub(r"\s+", " ", row.job_title).strip()
        matches = [cat for cat, pats in compiled.items() if all(p.search(title) for p in pats)]
        expected_status = "classified" if len(matches)==1 else "ambiguous" if matches else "unclassified"
        expected_category = matches[0] if len(matches)==1 else ""
        agreement = expected_status == row.classification_status and expected_category == row.job_category and json.loads(row.matched_categories)==matches
        checks = []
        if row.job_category == "ML Engineer":
            if not direct_ml.search(title): checks.append("ml_keyword_distant_from_engineer")
            if re.search(r"\bai\b", title, re.I) and not re.search(r"\b(?:ml|mlops|machine[\s-]+learning|deep[\s-]+learning|artificial[\s-]+intelligence)\b", title, re.I): checks.append("ai_only_context")
            if re.search(r"hardware|compiler|processor|manufacturing|controls|systems design|engine design|cloud engineer|sales engineer", title, re.I): checks.append("adjacent_engineering_scope")
            if re.search(r"\b(?:manager|director|head|vice president)\b", title, re.I): checks.append("managerial_role")
        elif row.classification_status == "ambiguous":
            checks.append("multiple_category_rules")
            if re.search(r"\bdata engineering architect\b", title, re.I): checks.append("data_engineering_architect_overlap")
            if "ML Engineer" in matches and not direct_ml.search(title): checks.append("ml_context_creates_cross_category_overlap")
        elif row.classification_status == "unclassified":
            if re.search(r"\bdata\b.{1,50}\b(?:analyst|scientist|engineer|architect)s?\b|\b(?:analyst|scientist|engineer|architect)s?\b.{1,50}\bdata\b", title, re.I): checks.append("noncontiguous_data_role_phrase")
            if context_ml.search(title) and not re.search(r"\bengineer(?:s|ing)?\b", title, re.I): checks.append("ml_context_without_engineer")
            if re.search(r"\bmls\b", title, re.I): checks.append("mls_abbreviation_requires_context")
            if re.search(r"\b(?:medical|laboratory|lab|technologist|technician|data entry|database administrator|data center|datacenter|sales)\b", title, re.I): checks.append("outside_five_role_scope")
        if re.search(r"&(?:nbsp|amp|#\d+);|\ufffd|\u00e2\u20ac", title): checks.append("title_encoding_artifact")
        keywords = [name for name, pat in {"AI":r"\bai\b", "ML":r"\bml\b", "MLOps":r"\bmlops\b", "Machine Learning":r"\bmachine[\s-]+learning\b"}.items() if re.search(pat,title,re.I)]
        category_rows.append({"job_link":row.job_link, "job_title":row.job_title, "existing_category":row.job_category,
                              "existing_status":row.classification_status, "matched_categories":row.matched_categories,
                              "source_rule_reproduction_matches":agreement, "has_close_ml_engineer_phrase":bool(direct_ml.search(title)),
                              "matched_ml_keywords":";".join(keywords), "potential_review_reasons":";".join(checks),
                              "review_note":"仅风险筛查，不是已确认误分类；不得自动改标签" if checks else "本轮规则未发现特定风险，不代表人工已确认"})
    category = pd.DataFrame(category_rows)
    check("All category results independently reproduce exact rules", category.source_rule_reproduction_matches.all())
    reason_records = []
    for scope, subset in [("ML Engineer",category.loc[category.existing_category.eq("ML Engineer")]),("Ambiguous",category.loc[category.existing_status.eq("ambiguous")]),("Unclassified",category.loc[category.existing_status.eq("unclassified")])]:
        for reason, chinese in reasons_zh.items():
            affected = subset.loc[subset.potential_review_reasons.str.split(";").map(lambda a:reason in a)]
            if len(affected):reason_records.append({"scope":scope,"reason":reason,"reason_zh":chinese,"rows":len(affected),"unique_titles":affected.job_title.nunique(),"percent_within_scope":len(affected)/len(subset)*100})
    reason_summary = pd.DataFrame(reason_records)

    # Purposeful high-frequency and fixed-seed samples; not an error-rate estimator.
    sample_pool = {}
    def add_samples(frame, stratum, maximum=5):
        if frame.empty:return
        frequent = frame.groupby("job_title").size().sort_values(ascending=False).index
        examples = frame.drop_duplicates("job_title").set_index("job_title").reindex(frequent).head(maximum).reset_index()
        for link in examples.job_link:sample_pool.setdefault(link,set()).add(stratum)
    ml = category.loc[category.existing_category.eq("ML Engineer")]
    for reason in reasons_zh:
        subset=ml.loc[ml.potential_review_reasons.str.split(";").map(lambda x:reason in x)]
        add_samples(subset,"ML风险:"+reason)
    add_samples(ml.loc[ml.potential_review_reasons.eq("")],"ML明确短语对照",5)
    for keyword in ["AI","ML","MLOps"]:
        add_samples(ml.loc[ml.matched_ml_keywords.str.split(";").map(lambda x:keyword in x)],"关键词覆盖:"+keyword,3)
    for status in ["ambiguous","unclassified"]:
        subset=category.loc[category.existing_status.eq(status)]
        add_samples(subset,"高频:"+status,10)
        for reason in reasons_zh:
            add_samples(subset.loc[subset.potential_review_reasons.str.split(";").map(lambda x:reason in x)],status+":"+reason,3)
    for link in ml.sample(min(10,len(ml)),random_state=4073).job_link: sample_pool.setdefault(link,set()).add("ML固定种子随机补充")
    samples=category.set_index("job_link").loc[list(sample_pool)].reset_index()
    samples["sampling_strata"]=samples.job_link.map(lambda s:";".join(sorted(sample_pool[s])))
    samples["title_occurrences_in_dataset"]=samples.job_title.map(labels.job_title.value_counts())
    def excerpt(link):
        text=summary_lookup[link]
        hit=re.search(r"machine learning|mlops|artificial intelligence|medical laboratory|clinical|compiler|hardware|manufacturing",text,re.I)
        start=max(0,hit.start()-70) if hit else 0
        return short(text[start:start+450],450)
    samples["summary_context_excerpt"]=samples.job_link.map(excerpt)
    samples["human_adjudication"]="PENDING"
    write_csv("job_category_quality_audit.csv",category)
    write_csv("job_category_review_samples.csv",samples)
    write_csv("job_category_reason_summary.csv",reason_summary)

    # Original baseline hashes are checked again after all read-only computations.
    unchanged = all(digest(ROOT/p)==h for p,h in watched.items())
    check("Every pre-existing inspected file unchanged during audit", unchanged)
    skill_flagged=skills.loc[skills.manual_review_required]
    existing_count=int(skills.existing_review_flags.ne("").sum())
    new_flag_count=int((skills.manual_review_required & skills.existing_review_flags.eq("")).sum())
    ml_risk=int(ml.potential_review_reasons.ne("").sum())
    category_counts=labels.assign(display=labels.job_category.where(labels.job_category.ne(""),labels.classification_status.str.title())).display.value_counts().rename_axis("类别或状态").reset_index(name="岗位数")
    category_counts["占全部岗位百分比"]=(category_counts['岗位数']/len(labels)*100).round(4)
    important_examples=skills.loc[skills.canonical_skill.isin(["bachelor's degree","life insurance","equal opportunity employer","nycbased","master data management","clinical experience"])][["canonical_skill","distinct_job_count","existing_review_flags","audit_categories","reason"]]
    sample_ml=samples.loc[samples.existing_category.eq("ML Engineer") & samples.potential_review_reasons.ne("")].head(10)
    sample_amb=samples.loc[samples.existing_status.eq("ambiguous")].head(6)
    sample_un=samples.loc[samples.existing_status.eq("unclassified")].head(10)
    report_parts=[
        "# Part 02 Final Quality Audit / 最终独立质量审核",
        "## 审核范围与结论",
        "本次只读取既有数据、脚本、CSV、NPZ、报告和 Manifest；未运行或导入 complete_part02.py，未使用 --overwrite-new，未改标签、删除技能或覆盖矩阵。所有新增审核文件仅位于 outputs/final_quality_audit/。比较用 TF-IDF 只在内存计算，不输出替代 NPZ。",
        f"技术检查通过 {len(validations)} 项，失败 {len(failures)} 项。" + ("失败项："+"；".join(failures) if failures else "没有发现文件损坏、维度错误或规则执行不一致。") + " 但技术一致性不等于语义质量通过。建议暂缓将 Part 02 作为‘语义审核完成的建模定稿’正式冻结；可以保留当前文件为可追溯的技术基线。",
        "## 1. 文件完整性与来源保护",
        f"按 completion Manifest 核对 {len(manifest['outputs'])} 个产物，另核对 {len(manifest['protected_input_hashes'])} 个受保护前序文件和新脚本，共 {len(integrity)} 个可与已记录 SHA-256 比较的文件。当前 completion Manifest 本身记录本轮起止哈希，不声称它拥有自校验哈希。所有逐文件路径、期望/实际哈希、CSV 行列数和 NPZ 维度均见 file_integrity_audit.csv。",
        table(integrity.loc[integrity.path.str.endswith((".csv",".npz")),["path","actual_rows","actual_columns","sha256_match","structure_status"]]),
        f"当前二进制矩阵 {b.shape[0]:,} × {b.shape[1]:,}，非零 {b.nnz:,}。原始 CSV、旧 prepare_part02.py、旧 Manifest、全部既有报告和图像的哈希均已复核。审核前后既有文件一致：{unchanged}。",
        "## 2. 719 种技能质量审核",
        f"审核 CSV 覆盖全部 {len(skills)} 种最终技能，不只是可疑子集。沿用旧标记的技能有 {existing_count} 种；本轮建议复核 {len(skill_flagged)} 种，其中新增标记 {new_flag_count} 种，另识别出 master data management 的旧学历标记误报。未标记不代表语义已人工认证。每种技能给出岗位支持数、原标记、独立审核类别、建议、真实示例岗位链接和标题。",
        "类别允许重叠；各类别岗位数是 DISTINCT job_link，不能跨类别相加为独立岗位总数。经验年限与学历/福利分开统计；零值也保留，避免把全量长表中的问题错误归到719列。",
        table(skill_summary), "### 关键证据", table(important_examples),
        "master data management 指主数据管理，原规则对 master 的泛化匹配产生误报。equal opportunity employer 是雇主声明；nycbased 是地点残留。学历与国籍/许可应由项目组决定是否移入资格条件属性。life insurance、health insurance、dental、vision、equity 等需看岗位上下文，可能是福利，也可能是领域知识；不得一刀切。ability to 开头的表达可能是真实软技能，不因句式直接剔除。",
        "### 建议人工复核的完整技能清单", table(skill_flagged[["canonical_skill","distinct_job_count","priority","audit_categories","recommendation"]]),
        "本轮审计使用显式词表与规则，覆盖已观察到的学历、福利、条件、套话和职业名，不是穷尽的语义检测器。原有1077个相似词候选仍未获人工裁定；诸如拼写/品牌简称的词汇碎片化也应在课程覆盖解释前处理。所有建议都只记录在审核目录。",
        "## 3. TF-IDF 缺失数据处理比较",
        "固定同一719列及二进制词频，分别用全部12217行和仅技能来源已知的12212行拟合；两者都 transform 全部行。后者仍保留143条‘来源已知但没有选中技能’的零行，以免混淆未知与真实未观察到选中词汇。五条未知行仍由行映射中的 skills_missing 标识，不当作确认无技能。",
        "平滑公式 idf(s)=ln((1+N)/(1+df(s)))+1；TF 为0/1，行向量做L2归一化。五条未知行都是零，故每列 df 不变。全量IDF相对已知数据IDF统一增加 ln(12218/12213)，但行归一化后的权重变化不再是统一加数。",
        table(pd.DataFrame([{"指标":k,"结果":v} for k,v in tfidf_stats.items() if not isinstance(v,(dict,list)) and k not in {"method","recommendation"}])),
        "### IDF 差异最大的相对影响示例", table(idf_comparison.sort_values("relative_idf_increase_percent",ascending=False).head(8)),
        "推荐：若项目组批准生成后续版本，描述性IDF使用来源已知12212行拟合，保留143条已知零行及缺失掩码。理由是缺失抽取不应充当‘该技能不存在’的证据；此次差异很小，是方法口径改进而非数值崩坏。当前矩阵可作为有明确缺失政策说明的技术基线保留。无论选哪种全量描述口径，Part03监督任务都必须在训练集重新选择词表、统计df并拟合IDF，不能沿用全数据预拟合值。",
        "两份比较 CSV 分别提供719列 IDF 与12217行的权重变化；零向量余弦相似度为未定义（空值），没有强行设为1。没有保存或覆盖任何现有/替代矩阵。",
        "## 4. 岗位分类质量审核",
        table(category_counts),
        "从 Manifest 读取规则，并以 AST 读取脚本中的常量交叉核对；未执行生产脚本。重新匹配全部标题后，检查已保存类别、状态和 matched_categories。规则执行一致只能证明实现正确，不能当作分类准确率。",
        table(pd.DataFrame([{"类别":k,"正则表达式（ML需同时满足）":" AND ".join(v)} for k,v in manifest['category_regex_rules'].items()])),
        f"对全部 {len(ml)} 条 ML Engineer 岗位（{ml.job_title.nunique()} 个不同标题）做风险筛查，其中 {ml_risk} 条出现至少一个本轮风险原因。筛查使用更紧邻的角色短语、AI-only语境、相邻工程领域和管理职责。它们是复核优先级，不是已确认误分类。",
        table(reason_summary),
        "风险类别可重叠，不能把计数相加当成误分类总数。ML规则只要求任意位置存在AI/ML上下文和engineer，可能将AI公司中的普通软件/硬件工程职位纳入；反之，非紧邻短语也可能是合理的ML基础设施岗位。Data Engineering Architect会同时触发工程和架构；Data Engineer with AI可能只是AI应用背景。Unclassified包含真正超出五类的医学/数据中心/销售岗位，以及由于不相邻词序而漏检的候选数据岗位。",
        f"保存 {len(samples)} 条真实复核样本：按风险分层取高频不同标题、加入AI/ML/MLOps覆盖、明确角色对照，并用 random_state=4073 追加10条ML岗位随机样本；同一岗位去重。样本非总体随机抽样，不能用来估算总体错误率。样本表保留完整job_link、标题、抽样原因和最多450字符摘要上下文，human_adjudication=PENDING。",
        "### ML Engineer 真实风险样本", table(sample_ml[["job_title","potential_review_reasons","summary_context_excerpt"]]),
        "### Ambiguous 真实样本", table(sample_amb[["job_title","matched_categories","potential_review_reasons"]]),
        "### Unclassified 真实样本", table(sample_un[["job_title","potential_review_reasons","summary_context_excerpt"]]),
        "MLS尤其不能简单改成ML：数据中既有 Senior MLS Engineer, Autonomous Driving Startup，也有 Medical Laboratory Scientist (MLS)。必须结合摘要确认，不能使用全局字符串替换。学历、行业角色与数据岗位标签都需明确项目范围。",
        "## 5. 需要人工处理的问题",
        "1. 逐项裁定可疑最终技能；将学历、国籍、安全许可、福利、雇主套话、地点等与技能概念区分，并审查master data management误报。\n2. 决定软技能与领域知识是否属于课程覆盖分母；对别名/同义词建立正式裁定，不能把字符相似等同语义相同。\n3. 明确IDF缺失数据口径并记录决定；若批准修改，再生成新版本矩阵和Manifest，本次不做。\n4. 人工复核ML边界、39条Ambiguous及高频Unclassified；区分分类规则漏检与岗位本来不属于五类。当前无人工真值，无法宣称准确率。",
        "## 6. 是否建议正式冻结 Part 02",
        ("暂缓正式冻结为语义审核完成的最终版本。文件和矩阵的技术完整性已通过，可归档为baseline；但词表仍混入明确非技能项，且岗位标签存在需要裁定的范围与覆盖问题。不能因25项原流水线检查或本次技术检查通过，就宣布719项均为有效技能或五分类为真值。" if not failures else "存在技术检查失败，不能冻结；应先处理失败项，再讨论语义冻结。"),
        "## 7. 进入 Part 03 前必须解决的问题",
        "- 对技能词表的非技能项、软技能和学历/资格条件确定处理政策；在课程覆盖计算前完成优先项的人工裁定。\n- 若做五类监督预测，先形成经过复核的标签政策/评估样本，并避免从标题生成标签又用相同标题词预测的循环验证。保留未分类/歧义，而非随意填充。\n- 分割时对相同summary和相同LinkedIn数字ID共同分组，防止重复信息泄漏；词表阈值、编码器和IDF只在训练集拟合。\n- 明确五条技能缺失岗位的纳入/排除及掩码语义；不能把零向量当作确证无技能。\n- 记录样本来自2024年且非随机、搜索国家是检索元数据；课程映射需使用真实课程材料。",
        "## 技术失败项", "无。" if not failures else "\n".join("- "+x for x in failures),
        "## 审核复现与文件清单",
        "仅新增审核脚本 run_final_quality_audit.py，输出存在时会拒绝覆盖。其使用现有.venv并只向本目录写结果；不会执行complete_part02.py。audit_evidence_manifest.json记录审核输入起止哈希、脚本哈希、包版本及结果文件哈希。",
        "\n".join(f"- `{(HERE/name).resolve()}`" for name in [Path(__file__).name]+OUTPUT_NAMES),
    ]
    (HERE/"part02_final_quality_audit.md").write_text("\n\n".join(report_parts)+"\n",encoding="utf-8")
    # Final integrity check includes the completion manifest and both source scripts.
    after = {p:digest(ROOT/p) for p in watched}
    check("Final original-file preservation",after==watched)
    evidence={"audit_script_sha256":digest(Path(__file__)),"python":sys.version,"interpreter":sys.executable,
              "packages":{k:importlib.metadata.version(k) for k in ['pandas','numpy','scipy','scikit-learn','Pillow']},
              "input_hashes_before":watched,"input_hashes_after":after,"passed_checks":validations,"failed_checks":failures,
              "selected_skill_review_count":len(skill_flagged),"selected_skills_with_previous_flags":existing_count,
              "newly_flagged_skill_count":new_flag_count,"skill_category_counts":skill_summary.to_dict('records'),
              "ml_review_rows":ml_risk,"category_review_sample_rows":len(samples),"category_reason_counts":reason_summary.to_dict('records'),
              "tfidf_comparison":tfidf_stats,"formal_freeze_recommended":False,
              "outputs":[{"file":name,"sha256":digest(HERE/name),"bytes":(HERE/name).stat().st_size} for name in OUTPUT_NAMES if name!='audit_evidence_manifest.json']}
    (HERE/"audit_evidence_manifest.json").write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"passed_checks":len(validations),"failed_checks":failures,"integrity_files":len(integrity),
                      "flagged_skills":len(skill_flagged),"previously_flagged":existing_count,"new_flags":new_flag_count,
                      "skill_categories":skill_summary.to_dict('records'),"ml_review_rows":ml_risk,
                      "category_reason_counts":reason_summary.to_dict('records'),"sample_rows":len(samples),
                      "tfidf":tfidf_stats,"files":[str((HERE/name).resolve()) for name in [Path(__file__).name]+OUTPUT_NAMES]},ensure_ascii=False,indent=2),flush=True)


if __name__ == '__main__':
    main()
