r"""Add missing STAT4073 Part 02 representations without changing verified artifacts.

Run: .venv\Scripts\python.exe -B scripts\complete_part02.py
Use --overwrite-new only after inspecting THIS script's previously generated files.
Original raw/processed data, reports, figures, script and manifest are never targets.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from difflib import SequenceMatcher
import hashlib
import importlib.metadata
import json
from pathlib import Path
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image
from scipy import sparse
import seaborn as sns
from sklearn.feature_extraction.text import TfidfTransformer

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/processed"
OUT = ROOT / "outputs"
FIG = OUT / "figures"
THRESHOLD = 50
# These three equivalences are the explicit examples supplied in the request.
# All other equivalences require human review, even when character similarity is 1.
ALIASES = {
    "powerbi": ("power bi", "ALIAS_POWERBI", "User-specified product-name spacing variant"),
    "nlp": ("natural language processing", "ALIAS_NLP", "User-specified abbreviation expansion"),
    "communication skills": ("communication", "ALIAS_COMMUNICATION", "User-specified generic skills suffix variant"),
}
# Exact standalone labels only. Do NOT blanket-exclude insurance, healthcare,
# benefits administration, 401k knowledge, or words embedded in longer skills.
BENEFITS = {
    "dental insurance", "vision insurance", "paid time off", "paid time off (pto)",
    "paid timeoff", "paid holidays", "company paid holidays", "paid vacation",
    "tuition reimbursement", "employee discounts", "paid parental leave",
    "401(k) matching", "401(k) match", "401k matching", "401k match",
    "401(k) with company match", "401k with company match", "401(k) with employer match",
}
UI_ITEMS = {"show more", "show less", "apply now", "click here"}
TITLE_RULES = {
    "Data Analyst": [r"\bdata[\s-]+analysts?\b"],
    "Data Scientist": [r"\bdata[\s-]+scientists?\b"],
    "Data Engineer": [r"\bdata[\s-]+engineer(?:s|ing)?\b"],
    # For ML, both patterns must match, in either order in the title.
    "ML Engineer": [r"\b(?:machine[\s-]+learning|ml|mlops|deep[\s-]+learning|artificial[\s-]+intelligence|ai)\b", r"\bengineer(?:s|ing)?\b"],
    "Data Architect": [r"\b(?:data|database)[\s-]+(?:warehouse[\s-]+|engineering[\s-]+)?architects?\b"],
}
CSV_FILES = ["skill_normalization_map", "skill_similarity_candidates", "skill_exclusion_log",
             "cleaned_skill_transactions", "selected_skill_frequency", "job_skill_matrix_rows",
             "job_skill_matrix_columns", "job_category_labels"]
NPZ_FILES = ["job_skill_binary_matrix", "job_skill_tfidf_matrix"]
NEW_FIGURES = ["11_canonical_skill_long_tail", "12_job_category_distribution", "13_top_selected_canonical_skills"]
REPORTS = ["skill_normalization_review.md", "job_category_label_report.md", "eda_report_addendum.md", "part02_completion_report.md"]


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def read(path):
    return pd.read_csv(path, dtype="string", keep_default_na=False, encoding="utf-8").replace("", pd.NA)


def textcell(value):
    if pd.isna(value):
        return "(missing)"
    value = re.sub(r"\s+", " ", str(value))
    if len(value) > 160:
        value = value[:157] + "..."
    return value.replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")


def mdtable(frame, limit=None):
    frame = frame if limit is None else frame.head(limit)
    return "\n".join(["| " + " | ".join(map(textcell, frame.columns)) + " |",
                      "| " + " | ".join(["---"] * len(frame.columns)) + " |"] +
                     ["| " + " | ".join(map(textcell, row)) + " |" for row in frame.itertuples(index=False, name=None)])


def report(name, paragraphs):
    (OUT / name).write_text("\n\n".join(paragraphs) + "\n", encoding="utf-8")


def canonical(skill):
    return ALIASES[skill][0] if skill in ALIASES else skill


def assess(skill):
    """Only explicit benefits/UI labels excluded; all other flags are review-only."""
    if skill in BENEFITS:
        return "employment_benefit", "exclude", "EXACT_BENEFIT", "Exact standalone employment-benefit label in documented whitelist"
    if skill in UI_ITEMS:
        return "website_ui_text", "exclude", "EXACT_UI", "Exact website-navigation/application artifact, not a skill"
    reasons = []
    if re.search(r"\b(?:\d+\+?\s*(?:years?|yrs?)|years? of experience)\b", skill):
        reasons.append("experience_requirement")
    if re.search(r"\b(?:bachelor|master|phd|degree|diploma|citizenship|work authorization)\b", skill):
        reasons.append("education_or_eligibility")
    if len(skill) > 100:
        reasons.append("long_description_over_100_characters")
    if len(skill.split()) >= 12 or re.match(r"^(?:must|you|we|candidate|applicant|responsible for|ability to)\b", skill):
        reasons.append("sentence_like_requirement")
    if not any(ch.isalnum() for ch in skill) or skill.isnumeric():
        reasons.append("potentially_invalid_token")
    if re.search(r"\b(?:insurance|benefits?|401k|retirement|vacation|holidays?|tuition|discounts?)\b|401\(k\)", skill):
        reasons.append("benefit_or_domain_ambiguous")
    if reasons:
        return ";".join(reasons), "retain_for_review", "REVIEW_ONLY", "Potential non-skill or extraction issue; may be valid domain knowledge, so retained"
    return None


def similarity_candidates(counts):
    """Bounded character candidate search, NOT an automatic semantic mapper.

    Compare short labels against frequent (>=50 jobs) anchors via trigram retrieval,
    then SequenceMatcher. Top five retrieval candidates and top three matches per
    source make the search reproducible and tractable; rare/rare pairs are omitted.
    """
    def form(s): return "".join(s.split())
    def grams(s): return {s[i:i + 3] for i in range(max(0, len(s) - 2))}
    eligible = sorted(s for s in counts.index if 5 <= len(form(s)) <= 60)
    anchors = [s for s in eligible if counts[s] >= THRESHOLD]
    forms = {s: form(s) for s in eligible}
    gramsets = {s: grams(forms[s]) for s in eligible}
    inverse = defaultdict(list)
    for anchor in anchors:
        for gram in gramsets[anchor]: inverse[gram].append(anchor)
    found = {}
    for source in eligible:
        overlap = Counter(a for g in gramsets[source] for a in inverse.get(g, []))
        retrieved = []
        for anchor, shared in overlap.items():
            if anchor == source or canonical(anchor) == canonical(source): continue
            size_ratio = min(len(forms[source]), len(forms[anchor])) / max(len(forms[source]), len(forms[anchor]))
            jaccard = shared / len(gramsets[source] | gramsets[anchor])
            if size_ratio >= .70 and jaccard >= .30:
                retrieved.append((jaccard, anchor))
        matched = []
        for jaccard, anchor in sorted(retrieved, key=lambda v: (-v[0], v[1]))[:5]:
            score = SequenceMatcher(None, forms[source], forms[anchor], autojunk=False).ratio()
            if score >= .90:
                matched.append((score, anchor, jaccard))
        for score, anchor, jaccard in sorted(matched, key=lambda v: (-v[0], v[1]))[:3]:
            a, b = sorted((source, anchor))
            found[(a, b)] = {"skill_a": a, "skill_b": b, "a_distinct_jobs": int(counts[a]), "b_distinct_jobs": int(counts[b]),
                             "character_similarity": round(score, 6), "trigram_jaccard": round(jaccard, 6),
                             "review_status": "pending_manual_review", "mapping_applied": False,
                             "reason": "Character similarity only; equivalence not established"}
    cols = ["skill_a", "skill_b", "a_distinct_jobs", "b_distinct_jobs", "character_similarity", "trigram_jaccard", "review_status", "mapping_applied", "reason"]
    return pd.DataFrame(found.values(), columns=cols).sort_values(["character_similarity", "skill_a", "skill_b"], ascending=[False, True, True]).reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overwrite-new", action="store_true", help="Inspect and regenerate only the new artifacts listed by this script")
    args = parser.parse_args()
    require(Path(sys.executable).resolve() == (ROOT / ".venv/Scripts/python.exe").resolve(), "Use the existing project .venv")
    require(sys.version_info[:3] == (3, 12, 7), "Expected Python 3.12.7")
    new_targets = [DATA / (n + ".csv") for n in CSV_FILES] + [DATA / (n + ".npz") for n in NPZ_FILES]
    new_targets += [FIG / (n + ".png") for n in NEW_FIGURES] + [OUT / n for n in REPORTS] + [OUT / "part02_completion_manifest.json"]
    existing = [{"path": str(p.relative_to(ROOT)), "sha256": digest(p), "bytes": p.stat().st_size} for p in new_targets if p.exists()]
    if existing:
        print("Inspected existing ADDITIONAL outputs:", json.dumps(existing), flush=True)
        require(args.overwrite_new, "Additional outputs already exist; inspect before --overwrite-new")

    original_manifest_path = OUT / "part02_manifest.json"
    original = json.loads(original_manifest_path.read_text(encoding="utf-8"))
    protected_paths = [ROOT / "scripts/prepare_part02.py", original_manifest_path]
    protected_paths += [ROOT / "data/raw" / (n + ".csv") for n in original["raw_sha256_before"]]
    protected_paths += [ROOT / row["file"] for row in original["outputs"] + original["figures"]]
    protected_paths += [OUT / n for n in ("data_cleaning_report.md", "feature_preparation_report.md", "eda_report.md", "part02_quality_control.md", "column_inspection_report.md")]
    protected = {str(p.relative_to(ROOT)): digest(p) for p in protected_paths}
    require(digest(ROOT / "scripts/prepare_part02.py") == original["script_sha256"], "Original preparation script changed")
    for name, value in original["raw_sha256_before"].items():
        path = ROOT / "data/raw" / (name + ".csv")
        require(digest(path) == value == original["raw_sha256_after"][name], f"Raw hash mismatch: {name}")
        frame = read(path)
        require(len(frame) == 12217 and frame.job_link.is_unique and frame.job_link.notna().all(), f"Raw key audit failed: {name}")
    verified = {}
    for row in original["outputs"]:
        path = ROOT / row["file"]
        require(digest(path) == row["sha256"], f"Original output checksum mismatch: {path}")
        frame = read(path)
        require(frame.shape == (row["rows"], row["columns"]), f"Original output dimensions mismatch: {path}")
        verified[path.stem] = frame
    for row in original["figures"]:
        path = ROOT / row["file"]
        require(digest(path) == row["sha256"], f"Original chart checksum mismatch: {path}")
        with Image.open(path) as im: im.verify()
    prior_reports = {n: (OUT / n).read_text(encoding="utf-8") for n in ("data_cleaning_report.md", "feature_preparation_report.md", "eda_report.md")}
    require("Distinct skill count" in (ROOT / "scripts/prepare_part02.py").read_text() and "median distinct skill count" in prior_reports["eda_report.md"], "Existing skill-count chart not documented")
    jobs = verified["cleaned_jobs"]
    oldlong = verified["job_skills_long"]
    n = len(jobs)
    require(jobs.job_link.is_unique and len(jobs) == 12217, "Invalid job universe")
    print("Existing raw data, five CSVs, ten charts, reports, script and manifest audited.", flush=True)

    initial_checklist = [
        ("Integration, source preservation, missingness and duplicate audit", "COMPLETED", "COMPLETED", "Verified original hashes, dimensions and source-key completeness; reused"),
        ("A. Rule-based normalization, canonical map and similarity candidates", "PARTIALLY COMPLETED", "COMPLETED", "Original whitespace/casefold baseline extended; ambiguous candidates remain review-only"),
        ("B. Non-skill detection, review log and conservative exclusions", "NOT COMPLETED", "COMPLETED", "Occurrence-level review log; narrow exact exclusions only"),
        ("C. At least 50 DISTINCT jobs per canonical skill", "NOT COMPLETED", "COMPLETED", "Recalculated after aliases and exclusions"),
        ("D. Sparse job-by-skill binary matrix with row/column maps", "NOT COMPLETED", "COMPLETED", "All jobs retained; missing-source masks provided"),
        ("E. Full-dataset descriptive TF-IDF matrix", "NOT COMPLETED", "COMPLETED", "Smoothed IDF and L2 normalization; not a supervised pre-fit"),
        ("F. Five heuristic job categories plus ambiguous/unclassified", "NOT COMPLETED", "COMPLETED", "Transparent regex rules; no tie-breaking assignment"),
        ("G1. Top skill frequency EDA", "COMPLETED", "COMPLETED", "Original chart reused; additional canonical-skill chart supplied"),
        ("G2. Long-tail skill frequency EDA", "NOT COMPLETED", "COMPLETED", "New log-log rank-frequency plot"),
        ("G3. Number of distinct skills per job EDA", "COMPLETED", "COMPLETED", "Verified and reused 10_skill_count.png; no duplicate chart"),
        ("G4. Five job category distribution EDA", "NOT COMPLETED", "COMPLETED", "New plot includes ambiguous and unclassified jobs"),
        ("G5. Country distribution EDA", "COMPLETED", "COMPLETED", "Reused 03_search_country.png; query-country caveat retained"),
        ("Reproducibility and final validation", "PARTIALLY COMPLETED", "COMPLETED", "Original pipeline kept; additional script and manifest cover new artifacts"),
    ]
    checklist = pd.DataFrame(initial_checklist, columns=["requirement", "before", "after", "evidence"])
    print(checklist[["requirement", "before"]].to_string(index=False), flush=True)

    # The mapping has one row per baseline skill, with ALL exact original variants.
    mapping = oldlong.groupby("skill", sort=True).agg(
        original_skill_variants_json=("skill_original", lambda s: json.dumps(sorted(set(s)), ensure_ascii=False)),
        source_distinct_jobs=("job_link", "nunique"), source_occurrences=("job_link", "size"),
    ).reset_index().rename(columns={"skill": "source_normalized_skill"})
    mapping["canonical_skill"] = mapping.source_normalized_skill.map(canonical)
    mapping["normalization_method"] = mapping.source_normalized_skill.map(lambda x: "whitespace_casefold+explicit_alias" if x in ALIASES else "whitespace_casefold_only")
    mapping["rule_id"] = mapping.source_normalized_skill.map(lambda x: ALIASES[x][1] if x in ALIASES else "BASELINE_IDENTITY")
    mapping["reason"] = mapping.source_normalized_skill.map(lambda x: ALIASES[x][2] if x in ALIASES else "No supported semantic equivalence applied; preserve baseline label")
    mapping["decision_status"] = mapping.source_normalized_skill.map(lambda x: "explicit_user_example_applied" if x in ALIASES else "baseline_retained")
    require(mapping.source_normalized_skill.is_unique, "Mapping source keys are not unique")
    original_counts = mapping.set_index("source_normalized_skill").source_distinct_jobs
    candidates = similarity_candidates(original_counts)
    print(f"Canonical map: {len(mapping):,} baseline skills; similarity review pairs: {len(candidates):,}.", flush=True)

    working = oldlong.copy()
    working["canonical_skill"] = working.skill.map(canonical)
    assessment = {s: assess(s) for s in sorted(set(working.canonical_skill))}
    flagged = working.canonical_skill.map(lambda x: assessment[x] is not None)
    log = working.loc[flagged].rename(columns={"skill": "source_normalized_skill"}).copy()
    for col, index in [("category", 0), ("action", 1), ("rule_id", 2), ("reason", 3)]:
        log[col] = log.canonical_skill.map(lambda s: assessment[s][index])
    # An occurrence is unambiguously traced by original job_link and skill_position.
    excluded_mask = working.canonical_skill.map(lambda x: assessment[x] is not None and assessment[x][1] == "exclude")
    retained = working.loc[~excluded_mask].copy()
    tx = retained.groupby(["job_link", "canonical_skill"], sort=True).agg(
        original_skills_json=("skill_original", lambda s: json.dumps(sorted(set(s)), ensure_ascii=False)),
        source_normalized_skills_json=("skill", lambda s: json.dumps(sorted(set(s)), ensure_ascii=False)),
        source_positions_json=("skill_position", lambda s: json.dumps(sorted(int(p) for p in s))),
        source_occurrence_count=("skill_position", "size"),
    ).reset_index()
    flags_for_canonical = {s: assessment[s][0] if assessment[s] and assessment[s][1] == "retain_for_review" else "" for s in assessment}
    tx["review_flags"] = tx.canonical_skill.map(flags_for_canonical)
    require(not tx.duplicated(["job_link", "canonical_skill"]).any(), "Duplicate canonical job-skill pairs")
    require(int(tx.source_occurrence_count.sum()) + int(excluded_mask.sum()) == len(oldlong), "Occurrence accounting does not reconcile")
    require(set(tx.job_link) <= set(jobs.job_link), "Unknown transaction job")
    frequency = tx.groupby("canonical_skill").job_link.nunique().rename("distinct_job_count").reset_index()
    frequency["percent_all_jobs"] = (frequency.distinct_job_count / n * 100).round(6)
    frequency = frequency.sort_values(["distinct_job_count", "canonical_skill"], ascending=[False, True]).reset_index(drop=True)
    selected = frequency.loc[frequency.distinct_job_count >= THRESHOLD].reset_index(drop=True)
    selected["minimum_distinct_jobs"] = THRESHOLD
    require(len(selected) > 0 and selected.canonical_skill.is_unique, "No selected vocabulary or duplicate skill")
    print(f"Excluded {int(excluded_mask.sum()):,} occurrences; retained {len(tx):,} unique pairs; selected {len(selected):,} skills.", flush=True)

    # Keep all source jobs in posting order, including five unknown skill fields.
    rows = pd.DataFrame({"row_index": np.arange(n), "job_link": jobs.job_link})
    rows["skills_missing"] = jobs.job_skills.isna()
    observed = oldlong.groupby("job_link").skill.nunique()
    clean_counts = tx.groupby("job_link").size()
    chosen_tx = tx.loc[tx.canonical_skill.isin(selected.canonical_skill)]
    selected_counts = chosen_tx.groupby("job_link").size()
    rows["observed_baseline_skill_count"] = rows.job_link.map(observed).astype("Int64")
    rows["cleaned_canonical_skill_count"] = rows.job_link.map(clean_counts).fillna(0).astype("Int64").mask(rows.skills_missing)
    rows["selected_skill_count"] = rows.job_link.map(selected_counts).fillna(0).astype("Int64").mask(rows.skills_missing)
    cols = selected[["canonical_skill", "distinct_job_count", "percent_all_jobs"]].copy()
    cols.insert(0, "column_index", np.arange(len(cols)))
    row_lookup = dict(zip(rows.job_link, rows.row_index))
    col_lookup = dict(zip(cols.canonical_skill, cols.column_index))
    matrix = sparse.coo_matrix((np.ones(len(chosen_tx), dtype=np.uint8),
                              (chosen_tx.job_link.map(row_lookup).to_numpy(dtype=int), chosen_tx.canonical_skill.map(col_lookup).to_numpy(dtype=int))),
                             shape=(n, len(cols)), dtype=np.uint8).tocsr()
    matrix.sort_indices()
    rows["zero_selected_skills"] = np.asarray(matrix.getnnz(axis=1)).ravel() == 0
    transformer = TfidfTransformer(norm="l2", use_idf=True, smooth_idf=True, sublinear_tf=False)
    weighted = transformer.fit_transform(matrix).tocsr()
    cols["idf"] = transformer.idf_
    require(matrix.shape == (n, len(selected)) and np.all(matrix.data == 1), "Non-binary or wrong-shaped matrix")
    require(matrix.nnz == len(chosen_tx), "Duplicate sparse pairs or lost pairs")
    require(np.array_equal(np.asarray(matrix.sum(axis=0)).ravel(), cols.distinct_job_count.to_numpy()), "Column frequency mismatch")
    require(np.array_equal(np.asarray(matrix.sum(axis=1)).ravel(), rows.selected_skill_count.fillna(0).to_numpy(dtype=int)), "Row count mismatch")
    require(rows.loc[rows.skills_missing, ["observed_baseline_skill_count", "cleaned_canonical_skill_count", "selected_skill_count"]].isna().all().all(), "Unknown skills must remain flagged and count-missing")
    require(np.isfinite(weighted.data).all() and (weighted.data > 0).all(), "Invalid TF-IDF data")
    expected_idf = np.log((1 + n) / (1 + cols.distinct_job_count.to_numpy(dtype=float))) + 1
    require(np.allclose(cols.idf, expected_idf), "TF-IDF IDF formula mismatch")
    expected_weighted = matrix.astype(float).multiply(expected_idf).tocsr()
    norms = np.sqrt(np.asarray(expected_weighted.multiply(expected_weighted).sum(axis=1)).ravel())
    inv = np.divide(1, norms, out=np.zeros_like(norms), where=norms > 0)
    expected_weighted = sparse.diags(inv).dot(expected_weighted).tocsr()
    difference = weighted - expected_weighted
    require(difference.nnz == 0 or np.max(np.abs(difference.data)) < 1e-12, "Independent TF-IDF calculation mismatch")

    compiled = {cat: [re.compile(p, re.I) for p in patterns] for cat, patterns in TITLE_RULES.items()}
    label_rows = []
    for link, title in jobs[["job_link", "job_title"]].itertuples(index=False, name=None):
        normalized = re.sub(r"\s+", " ", title).strip() if pd.notna(title) else ""
        matches = [cat for cat, rules in compiled.items() if all(rule.search(normalized) for rule in rules)]
        status = "classified" if len(matches) == 1 else ("ambiguous" if matches else "unclassified")
        reason = "Exactly one documented role rule matched: " + matches[0] if len(matches) == 1 else ("Multiple role rules matched; no priority tie-break: " + "; ".join(matches) if matches else "No explicit role rule matched; no inferred assignment")
        label_rows.append({"job_link": link, "job_title": title, "job_category": matches[0] if len(matches) == 1 else pd.NA,
                           "classification_status": status, "matched_categories": json.dumps(matches), "matched_category_count": len(matches), "reason": reason})
    labels = pd.DataFrame(label_rows)
    display_category = labels.job_category.fillna(labels.classification_status.str.title())
    category_counts = display_category.value_counts().reindex(list(TITLE_RULES) + ["Ambiguous", "Unclassified"], fill_value=0).rename_axis("category").reset_index(name="jobs")
    category_counts["percent_all_jobs"] = (category_counts.jobs / n * 100).round(4)
    require(labels.job_link.is_unique and set(labels.job_link) == set(jobs.job_link), "Labels lost/duplicated jobs")
    require(labels.loc[labels.classification_status.ne("classified"), "job_category"].isna().all(), "Ambiguous/unclassified jobs forced into a category")
    require(int(category_counts.jobs.sum()) == n, "Category counts do not reconcile")

    frames = dict(zip(CSV_FILES, [mapping, candidates, log, tx, selected, rows, cols, labels]))
    for name, frame in frames.items():
        frame.to_csv(DATA / (name + ".csv"), index=False, encoding="utf-8", na_rep="", lineterminator="\n")
    sparse.save_npz(DATA / "job_skill_binary_matrix.npz", matrix, compressed=True)
    sparse.save_npz(DATA / "job_skill_tfidf_matrix.npz", weighted, compressed=True)
    print("Sparse matrices and job labels created; validating and writing additional EDA.", flush=True)

    sns.set_theme(style="whitegrid", context="notebook")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    rank = np.arange(1, len(frequency) + 1)
    ax.plot(rank, frequency.distinct_job_count, color="#2879a8", linewidth=1.5)
    ax.axhline(THRESHOLD, color="#b54a40", linestyle="--", label=f"Selection threshold: {THRESHOLD} distinct jobs")
    ax.axvline(len(selected), color="#52854c", linestyle=":", label=f"{len(selected):,} selected skills")
    ax.set(xscale="log", yscale="log", xlabel="Canonical skill rank (log scale)", ylabel="Distinct job postings (log scale)", title="Long-tail frequency of canonical skills after conservative exclusions")
    ax.legend();fig.tight_layout();fig.savefig(FIG / (NEW_FIGURES[0] + ".png"), dpi=160);plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 5.5))
    sns.barplot(data=category_counts, x="jobs", y="category", color="#2879a8", ax=ax)
    ax.set(title="Heuristic job-title categories (all postings retained)", xlabel="Number of job postings", ylabel="Title-derived category / review status")
    ax.set_xlim(0, max(category_counts.jobs) * 1.35)
    for i, row in enumerate(category_counts.itertuples()):
        ax.text(row.jobs + max(category_counts.jobs) * .012, i, f"{row.jobs:,} ({row.percent_all_jobs:.1f}%)", va="center", fontsize=9)
    fig.tight_layout();fig.savefig(FIG / (NEW_FIGURES[1] + ".png"), dpi=160);plt.close(fig)
    top = selected.head(20)
    fig, ax = plt.subplots(figsize=(11, 8))
    sns.barplot(data=top, x="distinct_job_count", y="canonical_skill", color="#2879a8", ax=ax)
    ax.set(title="Top 20 selected canonical skills after conservative exclusions", xlabel="Distinct job postings (one count per job-skill pair)", ylabel="Canonical skill")
    ax.set_xlim(0, max(top.distinct_job_count) * 1.3)
    for i, row in enumerate(top.itertuples()):
        ax.text(row.distinct_job_count + max(top.distinct_job_count) * .01, i, f"{row.distinct_job_count:,} ({row.percent_all_jobs:.1f}%)", va="center", fontsize=9)
    fig.tight_layout();fig.savefig(FIG / (NEW_FIGURES[2] + ".png"), dpi=160);plt.close(fig)

    excluded = log.loc[log.action.eq("exclude")]
    review_only = log.loc[log.action.eq("retain_for_review")]
    singleton = int(frequency.distinct_job_count.eq(1).sum())
    stats = {
        "jobs": n, "baseline_skill_names": len(mapping), "canonical_names_before_exclusion": int(working.canonical_skill.nunique()),
        "canonical_names_after_exclusion": len(frequency), "selected_skills": len(selected),
        "below_threshold_skills_not_selected": len(frequency) - len(selected), "threshold_distinct_jobs": THRESHOLD,
        "source_token_occurrences": len(oldlong), "excluded_occurrences": len(excluded),
        "excluded_distinct_job_skill_pairs": len(excluded[["job_link", "canonical_skill"]].drop_duplicates()),
        "excluded_canonical_labels": int(excluded.canonical_skill.nunique()), "jobs_with_exclusions": int(excluded.job_link.nunique()),
        "retained_review_occurrences": len(review_only), "retained_review_labels": int(review_only.canonical_skill.nunique()),
        "cleaned_distinct_job_skill_pairs": len(tx), "similarity_candidate_pairs": len(candidates),
        "singleton_canonical_skills": singleton, "missing_skill_source_jobs": int(rows.skills_missing.sum()),
        "zero_matrix_rows": int(rows.zero_selected_skills.sum()), "observed_zero_matrix_rows": int((rows.zero_selected_skills & ~rows.skills_missing).sum()),
        "unclassified_jobs": int(labels.classification_status.eq("unclassified").sum()), "ambiguous_jobs": int(labels.classification_status.eq("ambiguous").sum()),
        "binary_shape": list(matrix.shape), "binary_nnz": int(matrix.nnz), "binary_density_percent": matrix.nnz / (matrix.shape[0] * matrix.shape[1]) * 100,
        "tfidf_shape": list(weighted.shape), "tfidf_nnz": int(weighted.nnz),
    }
    alias_audit = pd.DataFrame([{"source": source, "canonical": value[0], "source_jobs": int(original_counts.get(source, 0)),
                                 "canonical_jobs_after_union_before_exclusion": int(working.loc[working.canonical_skill.eq(value[0]), "job_link"].nunique()), "reason": value[2]} for source, value in ALIASES.items()])
    exclusions_summary = excluded.groupby(["canonical_skill", "rule_id"]).agg(occurrences=("job_link", "size"), jobs=("job_link", "nunique")).reset_index()
    review_summary = log.groupby(["category", "action"]).agg(occurrences=("job_link", "size"), canonical_labels=("canonical_skill", "nunique")).reset_index()
    normalization_notes = [
        "# Skill normalization and non-skill review", "## Preserved baseline",
        "The verified job_skills_long.csv remains unchanged. Each mapping row retains ALL exact original token variants as JSON, the baseline normalized label, canonical label, method, rule ID and reason. Original token occurrences remain traceable by (job_link, skill_position). Canonical transaction rows aggregate those occurrences without losing their original names or positions.",
        "## Applied rules", mdtable(alias_audit),
        "Only these three user-supplied equivalences are applied. No fuzzy decision changes the canonical map. Identity rows preserve every other baseline term. Counts after aliasing are DISTINCT job unions, not sums that double-count a job mentioning both aliases.",
        "## Character-similarity review", f"Generated {len(candidates):,} unique review pairs in skill_similarity_candidates.csv. For candidate retrieval only, remove whitespace; retain punctuation. Eligible labels have 5-60 characters after whitespace removal. Anchors occur in at least 50 distinct jobs. Retrieve by character trigrams with Jaccard >=0.30 and length ratio >=0.70; inspect the top 5 anchors per source, then require SequenceMatcher ratio >=0.90 and retain at most 3 per source. Ties are lexical. Existing explicit alias equivalents are omitted. No candidate is applied. This bounded search is not exhaustive and omits rare/rare pairs and short abbreviations. Character likeness does not establish semantic equivalence.",
        mdtable(candidates, 15),
        "## Exact automatic exclusion rules", "Employment-benefit whitelist (exact canonical labels only): " + ", ".join(f"`{s}`" for s in sorted(BENEFITS)) + ". UI-artifact whitelist: " + ", ".join(f"`{s}`" for s in sorted(UI_ITEMS)) + ".",
        "These rules operationalize skills for this baseline. Dental/vision insurance are treated as standalone employment benefits following the project example; review their log context if the project later includes insurance-domain expertise. Terms such as insurance, health insurance, life insurance, benefits administration and bare 401(k) are not automatically excluded because they can be domain knowledge. No whole-job deletion occurs.",
        mdtable(exclusions_summary), "## Suspicious content retained for review", mdtable(review_summary),
        "The exclusion log is a complete review log of suspicious TOKEN OCCURRENCES, not a list of all deleted jobs. action=exclude identifies the actual removals from derived transactions. action=retain_for_review identifies content still present. Experience/year requirements, education/eligibility terms, >100-character descriptions, sentence-like items (>=12 words or listed sentence prefixes), numeric/punctuation-only tokens and ambiguous benefit/domain mentions are flagged. Long descriptions may be legitimate compound skills. Every row has its original text, source position, canonical name, category, action and reason. Unflagged tokens remain unchanged apart from the documented canonical mapping.",
        "## Manual review required", "Review candidate synonym pairs, ambiguous insurance/benefit domain terms, experience requirements and long phrases. No manual approval is implied by inclusion in a candidate file. Changes should be explicit versioned rules in a future revision of complete_part02.py, with a new manifest; do not edit the verified originals. Thresholding does not turn a suspicious frequent phrase into a verified skill.",
    ]
    report("skill_normalization_review.md", normalization_notes)
    label_notes = ["# Five heuristic job-title categories", "## Rules and evaluation order",
        "Titles are preserved verbatim. Matching collapses whitespace and ignores case. The five rules are evaluated in the order below; this is output ordering, not a tie-breaking priority. For ML Engineer both expressions must match. Exactly one matched category is assigned. Multiple matches yield status=ambiguous and a missing category; no matches yield status=unclassified and a missing category. Every job remains present. job_type is never used.",
        mdtable(pd.DataFrame([{"category": k, "regex_rules": " AND ".join(v)} for k, v in TITLE_RULES.items()])),
        "Data Engineering roles are included by the Data Engineer regex; Database/Data Warehouse Architect roles are included by the Data Architect regex. ML/AI/MLOps/Deep Learning context plus an engineer/engineering token is a broad heuristic. Direct phrase rules intentionally leave many business, software, research and domain roles unclassified. Titles with several explicit roles are never forced into one class.",
        "## Counts (denominator: all 12,217 jobs)", mdtable(category_counts),
        "## Ambiguous examples", mdtable(labels.loc[labels.classification_status.eq("ambiguous"), ["job_title", "matched_categories", "reason"]].drop_duplicates(), 15),
        "## Frequent unclassified titles", mdtable(labels.loc[labels.classification_status.eq("unclassified"), "job_title"].value_counts().rename_axis("job_title").reset_index(name="jobs"), 15),
        "## Interpretation", "These are title-derived heuristic labels, not verified ground truth. Keyword coverage is intentionally limited; review unclassified and ambiguous titles before any supervised analysis. Predicting labels from the same title keywords would be circular. If categories are used as targets, avoid direct title/label leakage and clearly describe label construction. Preserve duplicate-ID/summary groups in splits. No curriculum coverage score can be inferred without curriculum data."]
    report("job_category_label_report.md", label_notes)
    eda_notes = ["# Part 02 EDA addendum - canonical skills and job categories",
        "The original eda_report.md and ten PNGs are preserved. Existing country distribution, baseline top skills and distinct-skill-count plots were verified and reused; these remain explicitly baseline rather than post-canonicalization statistics.",
        "## Reused charts", "![Baseline skills per job](figures/10_skill_count.png)\n\n![Search country distribution](figures/03_search_country.png)",
        "The original skill-count chart counts distinct whitespace/casefold-normalized skills per observed job, excludes the five missing source fields, and satisfies the requested distinct-skills-per-job EDA. Its baseline median is 23; it is not relabeled as a cleaned count. Search country is query metadata, not verified job geography.",
        "## Long-tail canonical frequency", f"![Long-tail canonical frequency](figures/{NEW_FIGURES[0]}.png)",
        f"After aliasing and narrow exclusions there are {len(frequency):,} canonical labels. {singleton:,} ({singleton/len(frequency):.2%}) appear in only one job. The >=50-distinct-job threshold retains {len(selected):,} skills and leaves {len(frequency)-len(selected):,} out of the matrix vocabulary; these labels remain in cleaned_skill_transactions.csv. Both axes use log scales; counts are distinct jobs.",
        "## Canonical top skills", f"![Canonical top skills](figures/{NEW_FIGURES[2]}.png)", mdtable(selected.head(10)),
        "Percentages use all postings, including five with unknown skills. Alias union counts prevent double counting; no claim of verified semantic demand is made for retained review-only labels.",
        "## Job categories", f"![Job categories](figures/{NEW_FIGURES[1]}.png)", mdtable(category_counts),
        "Ambiguous and unclassified statuses are shown explicitly rather than removed from the denominator. These categories describe title-rule matches, not work arrangements or verified ground truth.",
        "## Representation coverage", f"The sparse matrix has {int(rows.zero_selected_skills.sum()):,} all-zero rows: {int(rows.skills_missing.sum())} have unknown source skills and {int((rows.zero_selected_skills & ~rows.skills_missing).sum())} have observed source data but no selected retained skill. Consult skills_missing in the row map; zero cannot be interpreted as absence of skills for unknown records. The snapshot is from January 2024 and contains repeated descriptions and numeric job IDs; prevalence is descriptive of this collection."]
    report("eda_report_addendum.md", eda_notes)

    # Reload and independently verify serialized values; never alter originals.
    validations = {}
    for name, frame in frames.items():
        restored = read(DATA / (name + ".csv"))
        expected = frame.astype("string").replace("", pd.NA)
        # DataFrame indices are internal; index=False deliberately omits them.
        pd.testing.assert_frame_equal(restored.reset_index(drop=True), expected.reset_index(drop=True), check_dtype=False)
        validations["csv_roundtrip_" + name] = True
    for name, expected in [(NPZ_FILES[0], matrix), (NPZ_FILES[1], weighted)]:
        restored = sparse.load_npz(DATA / (name + ".npz"))
        require(restored.shape == expected.shape and (restored != expected).nnz == 0, f"Sparse roundtrip failed: {name}")
        validations["sparse_roundtrip_" + name] = True
    # Reconstruct selected pairs from stored row/column maps and sparse coordinates.
    rr, cc = matrix.nonzero()
    reconstructed = set(zip(rows.iloc[rr].job_link, cols.iloc[cc].canonical_skill))
    require(reconstructed == set(zip(chosen_tx.job_link, chosen_tx.canonical_skill)), "Matrix does not match selected transactions")
    require(int(excluded_mask.sum()) == len(log.loc[log.action.eq("exclude")]), "Exclusion log incomplete")
    require(set(working.skill) == set(mapping.source_normalized_skill), "Mapping does not cover all source labels")
    # Ensure all token provenance remains either excluded or aggregated in a transaction.
    provenance = {(row.job_link, int(position)) for row in tx.itertuples() for position in json.loads(row.source_positions_json)}
    removed = set(zip(excluded.job_link, excluded.skill_position.astype(int)))
    source_provenance = set(zip(oldlong.job_link, oldlong.skill_position.astype(int)))
    require(not (provenance & removed) and provenance | removed == source_provenance, "Token provenance lost or counted in both outcomes")
    for name in NEW_FIGURES:
        with Image.open(FIG / (name + ".png")) as im: im.verify()
        with Image.open(FIG / (name + ".png")) as im: im.load()
    require(all(digest(ROOT / p) == value for p, value in protected.items()), "Protected original changed")
    validations.update(original_hashes_unchanged=True, original_script_and_manifest_unchanged=True,
                       all_original_outputs_unchanged=True, canonical_map_covers_all_labels=True,
                       token_provenance_fully_accounted=True, missing_skill_flags_preserved=True,
                       threshold_uses_distinct_jobs=True, unique_canonical_transactions=True,
                       all_job_rows_preserved=True, sparse_binary_values_only=True,
                       sparse_coordinates_match_transactions=True, independent_tfidf_formula=True,
                       category_counts_reconcile=True, ambiguous_categories_not_forced=True,
                       new_pngs_readable=True)
    completion = ["# Part 02 completion report", "## 1. Original data overview",
        "Verified original sources: job_postings 12,217 x 15; job_skills 12,217 x 2; job_summary 12,217 x 2. All job_link sets match. Existing integrated_jobs is 12,217 x 17; cleaned_jobs is 12,217 x 28. Five skill fields and one location remain missing. Repeated descriptions (3,277 rows in 721 groups) and 13 repeated numeric LinkedIn IDs (26 rows) remain flagged, not deleted.",
        "## 2. Audit and requirement checklist", mdtable(checklist),
        "COMPLETED denotes the requested baseline deliverable and its validations. Human adjudication of flagged candidates remains pending by design; this is not a claim that every token or label has been semantically validated. The original script, manifest, five CSVs, ten figures and reports were checked before processing and are preserved byte-for-byte.",
        "## 3. Skill normalization", mdtable(alias_audit), f"The canonical map covers {len(mapping):,} baseline labels with full original-variant JSON and explicit reasons. {len(candidates):,} character-similarity pairs are review-only; none were applied. See [normalization review](skill_normalization_review.md) for all matching parameters and caveats.",
        "## 4. Non-skill detection and filtering", mdtable(exclusions_summary),
        f"Excluded {len(excluded):,} token occurrences ({len(excluded[['job_link','canonical_skill']].drop_duplicates()):,} distinct job-skill pairs) using narrow exact rules. Retained {len(review_only):,} suspicious occurrences for review. The occurrence-level skill_exclusion_log includes BOTH actions; only action=exclude was removed from the derived transactions. All original data remain intact. Full token provenance reconciles.",
        "## 5. Data reduction", mdtable(pd.DataFrame([{"metric": k, "value": stats[k]} for k in ["baseline_skill_names", "canonical_names_before_exclusion", "canonical_names_after_exclusion", "selected_skills", "below_threshold_skills_not_selected", "threshold_distinct_jobs"]])),
        "Selection uses distinct job_link counts AFTER canonicalization and exclusions. Duplicate mentions and aliases within a job count once. Low-frequency labels remain in cleaned transactions; no job is dropped. The retained count is calculated, not assumed from a previous trial.",
        "## 6. Binary matrix", f"CSR uint8 matrix: {matrix.shape[0]:,} rows x {matrix.shape[1]:,} columns; {matrix.nnz:,} ones; density {stats['binary_density_percent']:.4f}%. Row order follows cleaned_jobs; column order is descending distinct-job count then lexical skill. Row/column maps give explicit zero-based indices. Each canonical job-skill pair is unique. 1 means the skill is listed after the baseline rules; 0 means not observed among selected skills, not proof of lack of ability. Five missing-source jobs are retained as zero rows WITH skills_missing=True and nullable counts in the row map.",
        "## 7. TF-IDF matrix", "Implementation: sklearn.feature_extraction.text.TfidfTransformer(norm='l2', use_idf=True, smooth_idf=True, sublinear_tf=False). Input is the binary matrix, so tf is 0/1. idf(s) = ln((1 + N)/(1 + df(s))) + 1, with N = all 12,217 rows including the five flagged unknown rows. Multiply binary values by IDF, then normalize each nonzero row to Euclidean norm 1; zero rows remain zero. IDF is saved in the column map. Dimensions equal the binary matrix. Independent formula reconstruction and serialized reload passed.",
        "IDF gives relatively distinctive skills more weight than ubiquitous ones, but rare/noisy terms are not automatically informative. This is a full-dataset DESCRIPTIVE/UNSUPERVISED representation. Do not use this fitted vocabulary, >=50 filter, or IDF as a supervised train/test preprocessing fit; reselect/refit on training data only. No Part 03 model, clustering, association-rule mining or curriculum matching has been run.",
        "## 8. Five heuristic job categories", mdtable(category_counts), "See [category label report](job_category_label_report.md) for exact regex rules, evaluation order, reasons and ambiguous/unclassified examples. Every original job_title is preserved. Labels are heuristics, not ground truth; the same title keywords must not serve as predictors for labels they define.",
        "## 9. EDA", "Existing top-skills, country and distinct-skills-per-job figures were reused. New figures cover the canonical long tail, canonical top 20 and all five job categories plus unresolved statuses. [EDA addendum](eda_report_addendum.md) contains charts, actual findings and denominator definitions. The original eda_report.md remains unchanged to preserve the verified package.",
        "## 10. Limitations and review items", "Character candidates are not approved synonyms. Retained review-only requirements/benefits may enter the >=50 vocabulary and need domain adjudication; matrix construction is a documented baseline. Comma extraction can fragment compound phrases. Title rules leave ambiguous/unclassified jobs; they are retained. Missing skill rows require an explicit analysis policy. Group train/test splits using both summary identity and numeric LinkedIn IDs; inspect near-duplicates. Search-country bias, January 2024 coverage and extreme work-arrangement imbalance remain. Curriculum data were not supplied, so curriculum coverage is outside this preparation step.",
        "## 11. Reproducibility and validation", "Run `.\\.venv\\Scripts\\python.exe -B scripts\\complete_part02.py` from the project root. Requires the original verified files, unchanged hashes, Python 3.12.7 and existing packages. No installation is needed. Default behavior refuses existing new targets; inspect them before explicitly using --overwrite-new. That option affects ONLY this script's named new outputs, never prepare_part02.py, part02_manifest.json, raw files or verified earlier outputs. Rules and thresholds are embedded in the script. All new hashes, schemas, versions, source hashes, counts and validation results are in part02_completion_manifest.json. The manifest does not hash itself (to avoid a circular checksum).",
        mdtable(pd.DataFrame([{"check": k, "passed": v} for k, v in validations.items()])),
        "## Exact new artifact paths", "\n".join(f"- `{p.resolve()}`" for p in [Path(__file__)] + new_targets),
    ]
    report("part02_completion_report.md", completion)
    require(all(digest(ROOT / p) == value for p, value in protected.items()), "Protected file changed during report writing")
    output_entries = []
    for path in new_targets:
        if path.name == "part02_completion_manifest.json": continue
        require(path.exists(), f"Missing required output: {path}")
        entry = {"path": str(path.relative_to(ROOT)), "sha256": digest(path), "bytes": path.stat().st_size}
        if path.stem in frames:
            entry.update(rows=len(frames[path.stem]), columns=len(frames[path.stem].columns), column_names=list(frames[path.stem].columns))
        if path.suffix == ".npz": entry.update(shape=list(matrix.shape), nnz=int(matrix.nnz), format="CSR")
        output_entries.append(entry)
    new_manifest = {
        "script": str(Path(__file__).relative_to(ROOT)), "script_sha256": digest(Path(__file__)),
        "python": sys.version, "interpreter": sys.executable,
        "packages": {p: importlib.metadata.version(p) for p in ["pandas", "numpy", "scipy", "scikit-learn", "matplotlib", "seaborn", "Pillow"]},
        "protected_input_hashes": protected, "protected_hashes_after": {p: digest(ROOT / p) for p in protected},
        "outputs": output_entries, "statistics": stats, "category_counts": category_counts.to_dict("records"),
        "normalization_alias_rules": ALIASES, "benefit_exclusion_exact_labels": sorted(BENEFITS), "ui_exclusion_exact_labels": sorted(UI_ITEMS),
        "category_regex_rules": TITLE_RULES, "tfidf_parameters": transformer.get_params(),
        "tfidf_corpus_rows": n, "matrix_zero_semantics": "Unobserved selected skill; consult missing-source mask",
        "requirements": checklist.to_dict("records"), "validations": validations,
        "manual_review_pending": True, "all_automated_checks_passed": all(validations.values()),
        "inspected_existing_additional_outputs": existing,
    }
    (OUT / "part02_completion_manifest.json").write_text(json.dumps(new_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"validation": "PASS", "statistics": stats, "category_counts": category_counts.to_dict("records"), "top10": selected.head(10).to_dict("records")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
