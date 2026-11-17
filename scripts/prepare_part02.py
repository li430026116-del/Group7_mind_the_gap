"""Reproducible STAT4073 Part 02 preparation; never writes to data/raw.

Run from any directory with this project's .venv/Scripts/python.exe.
Existing outputs are inspected and protected unless --overwrite is explicit.
No estimator, encoder, scaler, or vocabulary for Part 03 is fitted here.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
OUTPUTS = ROOT / "outputs"
FIGURES = OUTPUTS / "figures"
NAMES = ("job_postings", "job_skills", "job_summary")
CSV_NAMES = ("integrated_jobs", "cleaned_jobs", "job_skills_long", "skill_frequency", "modeling_features")
FIG_NAMES = (
    "01_job_type", "02_job_level", "03_search_country", "04_top_locations",
    "05_top20_skills", "06_skill_comparison_country", "07_top_job_titles",
    "08_summary_length", "09_missing_values", "10_skill_count",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_csv(path):
    # Preserve literal text such as "NA". Only genuinely empty fields are missing.
    return pd.read_csv(path, dtype="string", encoding="utf-8", keep_default_na=False).replace("", pd.NA)


def clip(value, limit=100):
    if pd.isna(value):
        return "(missing)"
    text = re.sub(r"\s+", " ", str(value))
    return text if len(text) <= limit else text[:limit - 3] + "..."


def table(frame, limit=None):
    """Markdown without optional tabulate dependency or unbounded text output."""
    frame = frame if limit is None else frame.head(limit)
    def esc(value):
        return clip(value).replace("|", "\\|").replace("<", "&lt;").replace(">", "&gt;")
    lines = ["| " + " | ".join(map(esc, frame.columns)) + " |", "| " + " | ".join(["---"] * len(frame.columns)) + " |"]
    lines.extend("| " + " | ".join(esc(v) for v in row) + " |" for row in frame.itertuples(index=False, name=None))
    return "\n".join(lines)


def distribution(series):
    result = series.value_counts(dropna=False).rename_axis("value").reset_index(name="jobs")
    result["percent"] = (result.jobs / len(series) * 100).round(4)
    return result


def normalize(series):
    return series.str.replace(r"\s+", " ", regex=True).str.strip().str.casefold()


def write_report(name, lines):
    (OUTPUTS / name).write_text("\n\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overwrite", action="store_true", help="Replace inspected generated Part 02 artifacts only.")
    args = parser.parse_args()
    expected = ROOT / ".venv/Scripts/python.exe"
    require(Path(sys.executable).resolve() == expected.resolve(), "Use this project's .venv/Scripts/python.exe.")
    require(sys.version_info[:3] == (3, 12, 7), "This pipeline was prepared for the existing Python 3.12.7 environment.")
    targets = [PROCESSED / (n + ".csv") for n in CSV_NAMES]
    targets += [FIGURES / (n + ".png") for n in FIG_NAMES]
    targets += [OUTPUTS / n for n in ("data_cleaning_report.md", "feature_preparation_report.md", "eda_report.md", "part02_quality_control.md", "part02_manifest.json")]
    existing = [{"path": str(p.relative_to(ROOT)), "bytes": p.stat().st_size, "sha256": sha256(p)} for p in targets if p.exists()]
    if existing:
        print("Existing artifacts inspected:", json.dumps(existing, indent=2), flush=True)
        require(args.overwrite, "Existing Part 02 outputs protected. Review them before explicitly using --overwrite.")
    for directory in (PROCESSED, OUTPUTS, FIGURES):
        directory.mkdir(parents=True, exist_ok=True)

    hashes_before = {name: sha256(RAW / (name + ".csv")) for name in NAMES}
    frames = {name: read_csv(RAW / (name + ".csv")) for name in NAMES}
    for name, frame in frames.items():
        require("job_link" in frame, f"{name}: missing joining key")
        require(frame.job_link.notna().all() and frame.job_link.is_unique, f"{name}: null or duplicate job_link")
        require(frame.job_link.str.strip().ne("").all(), f"{name}: blank key")
    keysets = {name: set(frame.job_link) for name, frame in frames.items()}
    require(all(keys == keysets["job_postings"] for keys in keysets.values()), "Raw key sets differ; investigate before merging.")
    integrated = frames["job_postings"].copy()
    merge_audit = {}
    for name in ("job_skills", "job_summary"):
        integrated = integrated.merge(frames[name], on="job_link", how="left", validate="one_to_one", indicator="_match", sort=False)
        merge_audit[name] = {str(k): int(v) for k, v in integrated._match.value_counts().items()}
        require(integrated._match.eq("both").all(), f"Unmatched records for {name}")
        integrated = integrated.drop(columns="_match")
    require(integrated.shape == (12217, 17), f"Unexpected integrated shape {integrated.shape}")
    require(integrated.job_link.is_unique, "Integration multiplied keys")
    for name, frame in frames.items():
        aligned = integrated.set_index("job_link").loc[frame.job_link, frame.columns.drop("job_link")].reset_index()
        pd.testing.assert_frame_equal(aligned[frame.columns], frame.reset_index(drop=True))
    print("Integration validated:", integrated.shape, flush=True)

    cleaned = integrated.copy()
    n = len(cleaned)
    missing = integrated.isna().sum().rename_axis("column").reset_index(name="missing")
    missing["percent"] = (missing.missing / n * 100).round(4)
    missing_by_group = []
    for dimension in ("search_country", "job_type", "job_level"):
        grouped = integrated.groupby(dimension, dropna=False).agg(
            jobs=("job_link", "size"), missing_skills=("job_skills", lambda x: x.isna().sum()),
            missing_location=("job_location", lambda x: x.isna().sum()))
        grouped["missing_skills_percent"] = (grouped.missing_skills / grouped.jobs * 100).round(4)
        missing_by_group.append((dimension, grouped.reset_index()))
    for field in ("job_skills", "job_location", "job_summary"):
        cleaned[field + "_missing"] = integrated[field].isna().astype("boolean")
    date_audit = []
    for source, derived in (("last_processed_time", "last_processed_at_utc"), ("first_seen", "first_seen_date")):
        if source == "first_seen":
            parsed = pd.to_datetime(integrated[source], format="%Y-%m-%d", errors="coerce")
        else:
            parsed = pd.to_datetime(integrated[source], format="mixed", utc=True, errors="coerce")
        failed = integrated[source].notna() & parsed.isna()
        require(not failed.any(), f"Date parsing failures in {source}; no silent coercion allowed")
        cleaned[derived] = parsed
        date_audit.append({"source": source, "derived": derived, "parse_failures": int(failed.sum()), "minimum": str(parsed.min()), "maximum": str(parsed.max())})
    for source in ("got_summary", "got_ner", "is_being_worked"):
        token = normalize(integrated[source])
        require(token.dropna().isin(["t", "f"]).all(), f"Unexpected Boolean token in {source}")
        cleaned[source + "_bool"] = token.map({"t": True, "f": False}).astype("boolean")
    temporal_anomalies = int((cleaned.last_processed_at_utc < cleaned.first_seen_date.dt.tz_localize("UTC")).sum())

    # The full exact text determines groups; no approximate/fuzzy duplicate removal.
    cleaned["summary_group_id"] = cleaned.job_summary.map(lambda x: hashlib.sha256(x.encode("utf-8")).hexdigest() if pd.notna(x) else pd.NA).astype("string")
    group_sizes = cleaned.summary_group_id.value_counts()
    cleaned["summary_group_size"] = cleaned.summary_group_id.map(group_sizes).astype("Int64")
    summary_groups = cleaned.groupby("summary_group_id", dropna=True).agg(
        jobs=("job_link", "size"), companies=("company", "nunique"), titles=("job_title", "nunique"),
        locations=("job_location", "nunique"), example_company=("company", "first"), example_title=("job_title", "first"))
    repeats = summary_groups[summary_groups.jobs > 1].sort_values(["jobs", "example_company"], ascending=[False, True])
    repeated_stats = {
        "unique_texts": int(cleaned.job_summary.nunique()), "repeated_groups": len(repeats),
        "jobs_in_repeated_groups": int(repeats.jobs.sum()), "excess_occurrences": int((repeats.jobs - 1).sum()),
        "groups_with_multiple_companies": int((repeats.companies > 1).sum()),
        "groups_with_multiple_titles": int((repeats.titles > 1).sum()),
        "groups_with_multiple_locations": int((repeats.locations > 1).sum()),
    }
    # Investigate URL structure and job IDs without rewriting the original URLs.
    hosts = cleaned.job_link.map(lambda x: (urlsplit(x).hostname or "").lower())
    valid_host = hosts.eq("linkedin.com") | hosts.str.endswith(".linkedin.com")
    valid_url = valid_host & cleaned.job_link.map(lambda x: urlsplit(x).scheme in {"http", "https"} and urlsplit(x).path.startswith("/jobs/view/"))
    job_id = cleaned.job_link.str.extract(r"-(\d+)/?(?:[?#].*)?$", expand=False)
    cleaned["linkedin_job_id"] = job_id.astype("string")
    repeated_ids = cleaned.loc[job_id.duplicated(keep=False) & job_id.notna()].groupby("linkedin_job_id").agg(
        rows=("job_link", "size"), summaries=("summary_group_id", "nunique"),
        companies=("company", "nunique"), titles=("job_title", "nunique"), locations=("job_location", "nunique"))
    text_whitespace = []
    for col in integrated.columns:
        values = integrated[col].dropna()
        text_whitespace.append({"column": col, "whitespace_only": int(values.str.strip().eq("").sum()), "outer_whitespace": int(values.ne(values.str.strip()).sum())})
    unusual = {
        "unexpected_link_format": int((~valid_url).sum()), "unparsed_link_job_id": int(job_id.isna().sum()),
        "duplicate_numeric_job_id_excess": int(job_id.dropna().duplicated().sum()),
        "repeated_numeric_job_id_groups": len(repeated_ids),
        "rows_with_repeated_numeric_job_ids": int(repeated_ids.rows.sum()),
        "processed_before_first_seen": temporal_anomalies,
        "summaries_under_100_chars": int(cleaned.job_summary.str.len().lt(100).sum()),
        "unexpected_job_type": int((~cleaned.job_type.isin(["Onsite", "Hybrid", "Remote"])).sum()),
        "unexpected_job_level": int((~cleaned.job_level.isin(["Associate", "Mid senior"])).sum()),
    }

    # Long table preserves token occurrences, including repeated normalized skills.
    long = cleaned.loc[cleaned.job_skills.notna(), ["job_link", "job_skills"]].copy()
    long["skill_original"] = long.job_skills.str.split(",")
    long = long[["job_link", "skill_original"]].explode("skill_original", ignore_index=True)
    long["skill_position"] = long.groupby("job_link", sort=False).cumcount() + 1
    long["skill_original"] = long.skill_original.astype("string")
    long["skill"] = normalize(long.skill_original)
    empty_tokens = int(long.skill.eq("").sum())
    long = long.loc[long.skill.ne(""), ["job_link", "skill", "skill_original", "skill_position"]].reset_index(drop=True)
    require(long.skill.notna().all(), "Null normalized skill")
    require(set(long.job_link) <= set(cleaned.job_link), "Unknown key in long skills")
    unique_job_skills = long[["job_link", "skill"]].drop_duplicates()
    known_skills = int(cleaned.job_skills.notna().sum())
    frequency = long.groupby("skill", sort=True).agg(job_count=("job_link", "nunique"), occurrence_count=("job_link", "size"), original_variant_count=("skill_original", "nunique")).reset_index()
    frequency["percent_all_jobs"] = (frequency.job_count / n * 100).round(6)
    frequency["percent_jobs_with_skills"] = (frequency.job_count / known_skills * 100).round(6)
    frequency = frequency.sort_values(["job_count", "skill"], ascending=[False, True], kind="stable").reset_index(drop=True)
    counts = unique_job_skills.groupby("job_link").size()
    tokens = long.groupby("job_link").size()
    # Zero is only valid for an observed non-missing field containing no valid tokens.
    skill_count = cleaned.job_link.map(counts).fillna(0).astype("Int64").mask(cleaned.job_skills_missing)
    token_count = cleaned.job_link.map(tokens).fillna(0).astype("Int64").mask(cleaned.job_skills_missing)
    normalization_variants = long.groupby("skill").skill_original.nunique()
    skill_stats = {
        "token_rows": len(long), "distinct_normalized_skills": len(frequency), "jobs_with_skills": known_skills,
        "jobs_with_valid_tokens": int(long.job_link.nunique()), "empty_tokens_excluded": empty_tokens,
        "repeated_normalized_tokens_within_job": int(long.duplicated(["job_link", "skill"]).sum()),
        "normalized_skills_with_multiple_original_variants": int((normalization_variants > 1).sum()),
        "max_token_characters": int(long.skill.str.len().max()),
        "tokens_over_100_characters": int(long.skill.str.len().gt(100).sum()),
        "fields_with_semicolons": int(cleaned.job_skills.str.contains(";", regex=False, na=False).sum()),
        "fields_with_newlines": int(cleaned.job_skills.str.contains(r"[\r\n]", regex=True, na=False).sum()),
        "fields_with_commas_inside_parentheses": int(cleaned.job_skills.str.contains(r"\([^)]*,[^)]*\)", regex=True, na=False).sum()),
    }
    require(int(frequency.job_count.sum()) == len(unique_job_skills), "Skill frequency job-count reconciliation failed")
    require(int(frequency.occurrence_count.sum()) == len(long), "Skill occurrence reconciliation failed")

    # Features are unencoded, row-level inputs. Roles distinguish audit metadata.
    features = cleaned[["job_link", "linkedin_job_id", "summary_group_id", "summary_group_size"]].copy()
    features["first_seen_date"] = cleaned.first_seen_date
    categories = ("job_title", "company", "job_location", "search_city", "search_country", "search_position", "job_level", "job_type")
    for col in categories:
        features[col + "_normalized"] = normalize(cleaned[col])
    features["skill_count"] = skill_count
    features["skill_token_count"] = token_count
    features["summary_char_count"] = cleaned.job_summary.str.len().astype("Int64")
    features["summary_word_count"] = cleaned.job_summary.str.count(r"\b\w+\b").astype("Int64")
    features["title_char_count"] = cleaned.job_title.str.len().astype("Int64")
    for col in ("job_skills_missing", "job_location_missing", "job_summary_missing"):
        features[col] = cleaned[col]
    require(features.job_link.is_unique and len(features) == n, "Invalid feature rows")
    pd.testing.assert_frame_equal(cleaned[integrated.columns], integrated)

    dataframes = dict(zip(CSV_NAMES, (integrated, cleaned, long, frequency, features)))
    # CSV stores representations, not dtypes. Explicit reload guidance is in report.
    for name, frame in dataframes.items():
        frame.to_csv(PROCESSED / (name + ".csv"), index=False, encoding="utf-8", na_rep="", lineterminator="\n")
    print("Prepared cleaned data, long skills, frequencies and features:", skill_stats, flush=True)

    sns.set_theme(style="whitegrid", context="notebook")
    figure_findings = []
    def savefig(index, fig, finding):
        name = FIG_NAMES[index]
        fig.tight_layout()
        fig.savefig(FIGURES / (name + ".png"), dpi=160, bbox_inches="tight", metadata={"Software": "STAT4073 Part 02"})
        plt.close(fig)
        figure_findings.append((name, finding))

    def bar(index, series, title, ylabel, finding, total=n):
        series = series.sort_values(ascending=True)
        fig, ax = plt.subplots(figsize=(11, max(4, len(series) * .36 + 1.6)))
        labels = [clip(v, 65) for v in series.index]
        sns.barplot(x=series.values, y=labels, orient="h", color="#2879a8", ax=ax)
        ax.set(title=title, xlabel="Number of job postings", ylabel=ylabel)
        ax.set_xlim(0, max(series.values) * 1.3)
        for i, value in enumerate(series.values):
            ax.text(value + max(series.values) * .012, i, f"{value:,} ({value / total:.1%})", va="center", fontsize=9)
        savefig(index, fig, finding)

    jobtype = cleaned.job_type.value_counts()
    joblevel = cleaned.job_level.value_counts()
    countries = cleaned.search_country.value_counts()
    locations = cleaned.job_location.value_counts()
    titles = cleaned.job_title.value_counts()
    bar(0, jobtype, "Work arrangement: overwhelmingly Onsite", "Work arrangement (job_type)", f"Onsite: {jobtype.get('Onsite', 0):,} ({jobtype.get('Onsite', 0)/n:.2%}); Remote: {jobtype.get('Remote', 0):,}; Hybrid: {jobtype.get('Hybrid', 0):,}. The rare classes are too small for reliable unqualified comparisons; classification would be severely imbalanced.")
    bar(1, joblevel, "Job level distribution", "Job level", f"{joblevel.index[0]} accounts for {joblevel.iloc[0]:,} jobs ({joblevel.iloc[0]/n:.2%}). Only two level labels occur; validate their provenance before using them as targets.")
    bar(2, countries, "Search country distribution (query metadata)", "Search country", f"{countries.index[0]} accounts for {countries.iloc[0]:,} jobs ({countries.iloc[0]/n:.2%}). search_country is search metadata, not a verified job-location country.")
    bar(3, locations.head(15), "Top 15 reported job locations", "Job location", f"There are {len(locations):,} distinct non-missing location strings. The most frequent is {locations.index[0]} ({locations.iloc[0]:,} jobs); one location is missing. Cities, regions, and country-level strings may be mixed.")
    top20 = frequency.head(20).set_index("skill").job_count
    bar(4, top20, "Top 20 skills by distinct job postings", "Normalized skill", f"The leading skills are " + "; ".join(f"{row.skill}: {row.job_count:,} jobs ({row.percent_all_jobs:.2f}%)" for row in frequency.head(5).itertuples()) + ". Each job counts at most once per normalized skill; denominator includes all jobs, including five with unknown skills.")
    # Rates, not raw counts, prevent the largest country from dominating visually.
    country_skills = unique_job_skills.merge(cleaned[["job_link", "search_country"]], on="job_link", how="left", validate="many_to_one")
    top10 = list(frequency.head(10).skill)
    country_counts = pd.crosstab(country_skills.skill, country_skills.search_country).reindex(index=top10, columns=countries.index, fill_value=0)
    # Matplotlib expects a NumPy numeric array, not pandas nullable/object data.
    rates = (country_counts.div(countries, axis="columns") * 100).astype(float)
    fig, ax = plt.subplots(figsize=(10, 7))
    sns.heatmap(rates, annot=True, fmt=".1f", cmap="Blues", vmin=0, ax=ax, cbar_kws={"label": "% of all postings in search country"})
    ax.set(title="Top 10 skills: posting prevalence by search country", xlabel="Search country (all postings are denominator)", ylabel="Normalized skill")
    ax.set_xticklabels([f"{c}\n(n={countries[c]:,})" for c in rates.columns], rotation=0)
    lead = top10[0]
    savefig(5, fig, f"For {lead}, observed prevalence ranges from {rates.loc[lead].min():.1f}% to {rates.loc[lead].max():.1f}% across search countries. Rates use all postings within each country, not total skill tokens. These descriptive differences may reflect search terms, employers, missingness, and repeated templates; they are not population estimates or significance tests.")
    bar(6, titles.head(15), "Top 15 original job titles", "Job title", f"There are {len(titles):,} distinct original titles. {titles.index[0]} is most frequent ({titles.iloc[0]:,}, {titles.iloc[0]/n:.2%}); titles show a long tail. Search-position labels should not be substituted for actual titles.")
    lengths = features.summary_char_count.dropna().astype(int)
    fig, ax = plt.subplots(figsize=(10, 5))
    sns.histplot(lengths, bins=50, color="#2879a8", ax=ax)
    ax.axvline(lengths.median(), color="#c44e52", linestyle="--", label=f"Median = {lengths.median():,.0f}")
    ax.set(title="Job summary length distribution", xlabel="Original summary length (characters)", ylabel="Number of job postings")
    ax.legend()
    savefig(7, fig, f"Summary length median: {lengths.median():,.0f} characters; mean: {lengths.mean():,.1f}; range: {lengths.min():,}-{lengths.max():,}. {unusual['summaries_under_100_chars']} summaries have fewer than 100 characters and need review. Length measures include whitespace; no summaries were truncated in the CSVs.")
    fig, ax = plt.subplots(figsize=(10, 7))
    sns.barplot(data=missing, x="missing", y="column", color="#c44e52", ax=ax)
    ax.set(title="Missing values in the 17 original integrated fields", xlabel="Number of missing values", ylabel="Original column")
    ax.set_xlim(0, max(1, int(missing.missing.max())) * 1.5)
    for i, row in enumerate(missing.itertuples()):
        ax.text(row.missing + .08, i, f"{row.missing} ({row.percent:.4f}%)", va="center", fontsize=9)
    savefig(8, fig, "Only job_skills (5, 0.0409%) and job_location (1, 0.0082%) are missing. No imputation or row deletion was used. Whitespace-only strings are audited separately.")
    fig, ax = plt.subplots(figsize=(10, 5))
    observed_counts = skill_count.dropna().astype(int)
    sns.histplot(observed_counts, bins=50, color="#2879a8", ax=ax)
    ax.set(title="Distinct normalized skills per job (observed skill fields)", xlabel="Distinct skill count", ylabel="Number of job postings")
    savefig(9, fig, f"Among {known_skills:,} jobs with observed skill fields, median distinct skill count is {observed_counts.median():g}, mean {observed_counts.mean():.2f}, range {observed_counts.min()}-{observed_counts.max()}. Five unknown counts remain missing rather than zero; long lists may reflect extraction artifacts.")

    cleaning_lines = [
        "# Part 02 - Data integration and cleaning", "## Scope and preservation",
        f"Read all three raw files using Python {sys.version.split()[0]} and pandas {pd.__version__}. No raw file or original text field was changed; no job rows were removed. Integrated data: {n:,} rows x 17 columns. Cleaned data: {n:,} rows x {len(cleaned.columns)} columns, including all original columns and derived fields.",
        "Empty CSV fields are missing. Literal strings such as NA/NULL are preserved using keep_default_na=False. Whitespace is audited separately. CSV exports represent missing values as empty fields and Boolean values as True/False; CSV does not retain pandas dtypes.",
        "## Integration validation", "Both joins used how='left', validate='one_to_one', and indicators. Key sets were compared before merging, including right-only checks. Indicators were verified then removed to retain exactly 17 columns.",
        table(pd.DataFrame(merge_audit).T.reset_index(names="joined_table")),
        "## Missing-value distribution", table(missing),
    ]
    for dimension, frame in missing_by_group:
        cleaning_lines += [f"### By {dimension}", table(frame)]
    cleaning_lines += ["## Dates and Boolean flags", table(pd.DataFrame(date_audit)),
        "Original date strings remain intact. first_seen_date is a date-only datetime with no inferred timezone; last_processed_at_utc is parsed to UTC, retaining fractional seconds. Invalid non-missing dates cause the script to stop. Derived got_summary_bool, got_ner_bool, and is_being_worked_bool use the explicit t=True/f=False mapping with nullable Boolean dtype; unknown flags cause a failure.",
        "The four constant status columns remain in cleaned_jobs.csv: last_status, got_summary, got_ner, and is_being_worked. They are omitted from the feature table. Five missing skill fields remain despite got_ner=t; the flag is not proof of usable skill content.",
        "## Repeated summaries", table(pd.DataFrame([repeated_stats])),
        "Exact text repetition may represent shared templates, repostings, multi-location advertisements, or duplicated extraction. Multiple titles/locations/companies within groups support caution, but these data alone cannot identify the cause. Different job links are not automatically independent observations. No repeated summaries were deleted. summary_group_id is SHA-256 of the unmodified UTF-8 text; summary_group_size is audit metadata.",
        "Largest repeated-text groups (text withheld here to keep the report compact):", table(repeats.reset_index().drop(columns="summary_group_id"), 10),
        "## Unusual values and checks", table(pd.DataFrame([{"check": k, "count": v} for k, v in unusual.items()])), table(pd.DataFrame(text_whitespace)),
        "### URL hosts and repeated LinkedIn job IDs", table(hosts.value_counts().rename_axis("host").reset_index(name="jobs")),
        "Regional *.linkedin.com hosts are accepted LinkedIn URL forms, not invalid URLs or proof of a posting's country. The derived linkedin_job_id extracts the terminal numeric identifier and retains it as a string. Exact job_link remains the validated integration key. Distinct URL slugs can refer to the same numeric job ID; the following groups require entity-level review before deduplication or train/test splitting.",
        table(repeated_ids.reset_index()),
        f"{len(repeated_ids):,} numeric IDs occur in {int(repeated_ids.rows.sum()):,} rows; {int((repeated_ids.summaries > 1).sum())} of those ID groups has multiple exact summaries. Therefore grouping solely by summary_group_id would not cover all potential identity leakage. Preserve both identifiers and construct a split policy that keeps rows sharing either numeric job ID or exact summary together. No records were removed or coalesced.",
        "Shortest summaries (review examples, original values retained in CSV):", table(cleaned.assign(chars=features.summary_char_count).sort_values("chars")[["job_title", "company", "chars", "job_summary"]], 5),
        "job_type describes work arrangement, not contract type. Only two job_level labels occur. search_country/search_city/search_position are collection metadata, not verified location or occupation labels. No geographic corrections, URL canonicalization, text rewriting, or arbitrary fills were applied.",
        "## Decisions for Part 03", "Retain all rows; address missing skills per task. Use both numeric job identity and exact-summary groups for leakage-aware splits and investigate near-duplicates later. Do not use summary_group_size or collection/status metadata as predictors without a clear justification. The extreme work-arrangement imbalance rules out casual interpretation of accuracy. Review short summaries and long skill tokens before semantic analysis.",
    ]
    write_report("data_cleaning_report.md", cleaning_lines)

    feature_schema = []
    for col in features:
        if col == "job_link": role = "identifier / join only"
        elif col == "linkedin_job_id": role = "numeric URL identifier stored as text; identity/split metadata, not predictor"
        elif col == "summary_group_id": role = "group-aware split metadata; not predictor"
        elif col == "summary_group_size": role = "audit only; not predictor (full-snapshot frequency)"
        elif col == "first_seen_date": role = "temporal split metadata; evaluate before predictor use"
        elif col.startswith("search_"): role = "search metadata; optional categorical covariate with provenance caveat"
        elif col.endswith("_normalized"): role = "candidate categorical input; potential target must be excluded from X"
        elif col.endswith("_missing"): role = "missingness indicator; check for constant values in chosen subset"
        else: role = "candidate numeric input; missingness preserved"
        feature_schema.append({"column": col, "dtype_in_memory": str(features[col].dtype), "missing": int(features[col].isna().sum()), "role": role})
    feature_lines = [
        "# Part 02 - Feature preparation", "## Skill parsing and preservation",
        "1. Preserve the entire original job_skills field in integrated_jobs.csv and cleaned_jobs.csv.\n2. For non-missing fields only, split on literal commas as requested.\n3. Preserve each original substring, including surrounding whitespace, in skill_original; retain its one-based skill_position.\n4. Derive skill by collapsing whitespace, stripping outer whitespace, and Unicode casefolding. Keep punctuation, abbreviations, and word order. No fuzzy matching, stemming, synonyms, or spelling repairs.\n5. Exclude only empty normalized tokens from the long table. Keep repeated non-empty tokens as occurrences. Missing source fields generate no invented skill rows.\n6. Count distinct jobs per normalized skill for prevalence; separately count all token occurrences. Denominators are explicit.",
        table(pd.DataFrame([{"measure": k, "value": v} for k, v in skill_stats.items()])),
        "Comma splitting is a mechanical extraction assumption. A comma embedded in a skill phrase can over-split it. Semicolons and slashes are retained, not treated as extra separators; long descriptive tokens may not be atomic skills. Capitalization can sometimes encode meaning, so original tokens remain available for reversals. All variant counts include original whitespace differences.",
        "Longest normalized tokens for review:", table(long.assign(characters=long.skill.str.len()).sort_values("characters", ascending=False)[["skill", "characters", "skill_original"]].drop_duplicates("skill"), 5),
        "## Output contracts",
        f"- job_skills_long.csv: {len(long):,} token-occurrence rows; job_link, skill, skill_original, skill_position. job_link is intentionally repeated. (job_link, skill_position) uniquely identifies a retained token; (job_link, skill) may repeat. Join original job_skills from cleaned_jobs with many_to_one validation when needed.\n- skill_frequency.csv: {len(frequency):,} normalized skills; job_count (distinct jobs), occurrence_count (including repetition), original_variant_count, percent_all_jobs (denominator {n:,}), percent_jobs_with_skills (denominator {known_skills:,}).\n- modeling_features.csv: {n:,} job rows and {len(features.columns)} columns. It is an unencoded, task-neutral feature table, not an immediately numeric estimator matrix.",
        "## Feature transformations", table(pd.DataFrame(feature_schema)),
        "Categorical *_normalized fields apply only whitespace collapse/strip/casefold; original labels remain in cleaned_jobs. skill_count counts distinct normalized skills; skill_token_count counts retained occurrences. Both remain missing for the five unknown source fields. Summary/title character counts use original strings including whitespace. summary_word_count counts Unicode regex \\b\\w+\\b tokens, an approximate length measure rather than linguistic tokenization. Missing flags come from original fields. No imputation, scaling, one-hot encoding, TF-IDF, feature selection, or model fitting has been performed.",
        "## Top skills", table(frequency.head(20)),
        "## Handoff to Part 03",
        "Choose a research task and target first. Exclude identifiers, grouping metadata, target-derived inputs, and unsuitable collection metadata from predictors. Keep records connected by either summary_group_id or linkedin_job_id in the same split; summary groups alone miss one repeated-ID group with different descriptions. Assess broader reposting and company leakage. Split before fitting imputers, encoders, scalers, or text vocabularies; skill_frequency.csv is descriptive full-data EDA, not a training-derived vocabulary. High-cardinality title/company/location fields need a task-specific encoding plan. No missing skill field should silently become an all-zero skill vector without an unknown-data policy. For association analysis, derive transactions from distinct (job_link, skill) pairs and document missing exclusions. No Part 03 algorithms were run.",
        "## Reproduction and reload",
        "Run from the project root: `.\\.venv\\Scripts\\python.exe -B scripts\\prepare_part02.py`. A rerun refuses to overwrite existing target artifacts by default. Inspect them first and explicitly add `--overwrite` to regenerate only the listed Part 02 outputs. Raw data is never a target.",
        "Reload CSVs with dtype='string', keep_default_na=False, then map empty fields to pd.NA. Parse first_seen_date with pandas.to_datetime; parse last_processed_at_utc with utc=True and format='mixed'. Map True/False strings to nullable Boolean; convert count/position columns to nullable Int64 and percentages to numeric. The manifest records dtypes, dimensions, checksums, and package versions. Preserve the manifest and this script alongside the outputs.",
    ]
    write_report("feature_preparation_report.md", feature_lines)
    eda_lines = ["# Part 02 - Exploratory data analysis", f"Population: all {n:,} supplied postings. Descriptive snapshot, not a random sample of the job market. All rows are retained; skill and summary repetition can affect prevalence. Date coverage is January 2024, not current market data. No predictive or clustering algorithms were run."]
    for index, (name, finding) in enumerate(figure_findings, 1):
        eda_lines += [f"## {index}. {name[3:].replace('_', ' ').title()}", f"![{name}](figures/{name}.png)", finding]
    eda_lines += ["## Cross-cutting limitations", f"{repeated_stats['jobs_in_repeated_groups']:,} postings belong to repeated-summary groups, which can inflate apparent independent support. Additionally, {len(repeated_ids)} numeric LinkedIn job IDs occur across {int(repeated_ids.rows.sum())} unique URL rows; one such ID group has different descriptions. Country distributions reflect query metadata and search coverage. Skill normalization does not resolve synonyms, compound phrases, or extraction errors. Review exact and near duplicates before split design, and use training-only transformations for Part 03."]
    write_report("eda_report.md", eda_lines)

    # Full read-back tests: shapes, values, masks, keys, and aggregation contracts.
    qc = []
    for name, original in dataframes.items():
        path = PROCESSED / (name + ".csv")
        reopened = read_csv(path)
        require(reopened.shape == original.shape, f"Shape changed on reopening {name}")
        require(reopened.columns.tolist() == original.columns.tolist(), f"Column order changed: {name}")
        require(reopened.isna().sum().tolist() == original.isna().sum().tolist(), f"Unexpected missing values on export: {name}")
        # Datetimes are separately parsed, because their CSV formatting may vary.
        for col in original:
            if pd.api.types.is_datetime64_any_dtype(original[col]):
                restored = pd.to_datetime(reopened[col], format="mixed", utc=isinstance(original[col].dtype, pd.DatetimeTZDtype))
                pd.testing.assert_series_equal(restored, original[col], check_dtype=False)
            else:
                pd.testing.assert_series_equal(reopened[col], original[col].astype("string"), check_dtype=False)
        if name in {"integrated_jobs", "cleaned_jobs", "modeling_features"}:
            require(reopened.job_link.is_unique and reopened.job_link.notna().all(), f"Bad reopened key: {name}")
        if name == "job_skills_long":
            require(not reopened.duplicated(["job_link", "skill_position"]).any(), "Duplicate token positions")
        if name == "skill_frequency":
            require(reopened.skill.is_unique and reopened.skill.notna().all(), "Duplicate frequency rows")
        qc.append({"file": str(path.relative_to(ROOT)), "rows": len(original), "columns": len(original.columns), "readback": "PASS (all values and missing masks)", "sha256": sha256(path)})
    for fig in FIG_NAMES:
        path = FIGURES / (fig + ".png")
        require(path.exists() and path.stat().st_size > 1000, f"Missing/empty chart: {path}")
        pixels = plt.imread(path)
        require(pixels.ndim == 3 and pixels.shape[0] > 100, f"Invalid PNG: {path}")
    hashes_after = {name: sha256(RAW / (name + ".csv")) for name in NAMES}
    require(hashes_before == hashes_after, "Raw data hashes changed")
    original_hashes = {"job_postings": "11146785a447cb571d0082b14d4151db7b8d2fe7369a8968fe1bb8500803bc3c", "job_skills": "916c1eb6a807ba8e2b48590c7089493e21586edf17e60b4326a1af017ac99b49", "job_summary": "7527ef82064aa355370a8820dc6d08b94881df1531f32be1e7c0a5096f925ba0"}
    require(hashes_after == original_hashes, "Sources differ from the prior column-inspection audit")
    manifest = {
        "python": sys.version, "interpreter": sys.executable,
        "packages": {name: importlib.metadata.version(name) for name in ("pandas", "numpy", "matplotlib", "seaborn")},
        "raw_sha256_before": hashes_before, "raw_sha256_after": hashes_after,
        "merge_indicators": merge_audit, "outputs": qc, "repeat_summary_stats": repeated_stats,
        "skill_stats": skill_stats, "unusual_values": unusual, "feature_schema": feature_schema,
        "dataframe_dtypes": {name: {col: str(dtype) for col, dtype in frame.dtypes.items()} for name, frame in dataframes.items()},
        "figures": [{"file": str((FIGURES / (name + '.png')).relative_to(ROOT)), "sha256": sha256(FIGURES / (name + '.png'))} for name in FIG_NAMES],
        "prior_existing_outputs_inspected": existing, "script_sha256": sha256(Path(__file__)),
        "all_checks_passed": True,
    }
    (OUTPUTS / "part02_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    write_report("part02_quality_control.md", [
        "# Part 02 - Quality control", "All automated checks passed.", table(pd.DataFrame(qc).drop(columns="sha256")),
        "- Integrated shape is exactly 12,217 x 17. Both source-key comparisons and merge indicators match fully.\n- All 12,217 job keys remain unique in integrated, cleaned, and modeling tables.\n- Every original field matches its source after integration, and original fields remain unchanged in cleaned data.\n- All five CSVs reopen with identical values, missing masks, shape, and column order; datetime columns are checked after parsing.\n- Long-table token positions are unique per job; repeated skills are deliberately retained as occurrences. Frequency aggregates reconcile to distinct job-skill pairs and all occurrences.\n- All 10 PNGs exist and decode successfully.\n- Source SHA-256 hashes match before/after processing and the earlier column-inspection report.\n- No raw files, packages, Git state, or notebooks were changed by this script.",
        "## Original file integrity", table(pd.DataFrame([{"file": name + '.csv', "sha256": value, "unchanged": "Yes"} for name, value in hashes_after.items()])),
        "## Remaining concerns", f"Preserved missing values: five skills and one location. Repeated-summary groups: {len(repeats):,}; jobs in these groups: {repeated_stats['jobs_in_repeated_groups']:,}. Repeated numeric LinkedIn IDs: {len(repeated_ids)}, covering {int(repeated_ids.rows.sum())} rows, including one ID group with different exact summaries. Summary texts under 100 characters: {unusual['summaries_under_100_chars']}. Comma splitting may over-split compound skill phrases; no fuzzy corrections were applied. Extreme work-arrangement imbalance, search-driven sampling, and 2024 snapshot coverage limit generalization.",
        "## Readiness", "Ready for Part 03 task design and leakage-aware splitting. Modeling features are intentionally unencoded and preserve missingness; choose target, split/group policy, handling of missing skills, categorical encoders, and training-only text transformations before fitting algorithms. This is not a claim that a final estimator matrix or validated target already exists.",
    ])
    print(json.dumps({"qc": "PASS", "csv_shapes": {k: list(v.shape) for k, v in dataframes.items()}, "summary_repeats": repeated_stats, "skill_stats": skill_stats, "unusual": unusual, "top_skills": frequency.head(5).to_dict("records"), "skill_count_median": float(observed_counts.median()), "charts": len(FIG_NAMES)}, indent=2), flush=True)


if __name__ == "__main__":
    main()
