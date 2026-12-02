from pathlib import Path
import hashlib
import io
import json
import pandas as pd
import streamlit as st
from dql.engine import Rule, course_rules, read_csv, validate, transform, make_report
from dql.storage import save_run, list_runs

ROOT = Path(__file__).parent
DB = ROOT / "data" / "history.sqlite"
st.set_page_config(page_title="Data Quality Lab", page_icon="🔬", layout="wide")
st.title("Data Quality Lab")
st.caption("Inspect your data. Understand the problems. Make traceable changes.")

with st.sidebar:
    st.header("Data source")
    upload = st.file_uploader("UTF-8 CSV", type="csv")
    use_demo = st.checkbox("Use sample course data", value=upload is None)
    separator = st.selectbox("Delimiter", [",", ";", "\t"], format_func=lambda x: "Tab" if x == "\t" else x)
    profile = st.radio("Validation profile", ["Education courses", "Custom"])
    st.caption("Files are processed by this app's server. Run locally for private data. History is saved locally only when requested.")

if not use_demo and upload is None:
    st.info("Upload a CSV or enable the sample dataset.")
    st.stop()
raw = (ROOT / "examples" / "courses.csv").read_bytes() if use_demo else upload.getvalue()
filename = "courses.csv" if use_demo else upload.name
if len(raw) > 20*1024*1024:
    st.error("This prototype supports files up to 20 MB.")
    st.stop()
try:
    df = read_csv(io.BytesIO(raw), separator)
except (ValueError, UnicodeError, pd.errors.ParserError) as exc:
    st.error(f"Could not read CSV: {exc}")
    st.stop()
if len(df.columns) == 1:
    st.warning("Only one column detected. Check the delimiter if this is unexpected.")

with st.expander("Configure validation rules", expanded=profile == "Custom"):
    st.caption("Empty optional fields are skipped. Add a required rule when blanks must fail. Dates use YYYY-MM-DD. Allowed values are comma-separated. date_after references another column. minimum takes a number.")
    from dataclasses import asdict
    base = course_rules() if profile == "Education courses" else [Rule(str(df.columns[0]), "required"), Rule("*", "duplicate_row")]
    edited = st.data_editor(pd.DataFrame([asdict(r) for r in base]), num_rows="dynamic", hide_index=True,
        key=f"rules-{profile}-{hashlib.sha256(raw).hexdigest()[:12]}",
        column_config={"kind": st.column_config.SelectboxColumn(options=["required", "unique", "number", "minimum", "allowed", "date", "date_after", "outlier", "duplicate_row"], required=True),
                       "severity": st.column_config.SelectboxColumn(options=["error", "warning"], required=True)})
try:
    rules = [Rule(**{k: str(v) if pd.notna(v) else "" for k, v in row.items()}) for row in edited.to_dict("records")]
    for rule in rules:
        if rule.severity not in ("error", "warning"):
            raise ValueError("Choose error or warning for each rule.")
        if rule.kind == "minimum" and not __import__('math').isfinite(float(rule.value)):
            raise ValueError("Minimum must be finite.")
    issues = validate(df, rules)
except (ValueError, TypeError) as exc:
    st.error(f"Invalid rule configuration: {exc}")
    st.stop()
report = make_report(df, issues, rules)
a, b, c, d = st.columns(4)
a.metric("Records", len(df)); b.metric("Rows with errors", report["rows_with_errors"])
c.metric("Rule violations", report["error_count"]); d.metric("Warnings", report["warning_count"])
if report["schema_errors"]:
    st.error(f"{report['schema_errors']} schema violations: required columns are missing. See results.")

overview, results, repairs, exports, history = st.tabs(["Overview", "Check results", "Repair preview", "Export report", "Run history"])
with overview:
    st.subheader("Original data")
    st.dataframe(df, use_container_width=True)
    st.dataframe(pd.DataFrame({"column": df.columns, "empty_values": [int(df[c].str.strip().eq("").sum()) for c in df], "distinct_values": [df[c].nunique() for c in df]}), hide_index=True)
    st.caption("All fields are loaded as text to preserve leading zeros and literal values such as NA.")
with results:
    st.caption("Record numbers start at 1 after the header. Record 0 indicates a schema problem. Multiple issues can affect one record.")
    severities = st.multiselect("Severity", ["error", "warning"], default=["error", "warning"])
    filtered = issues[issues.severity.isin(severities)]
    st.dataframe(filtered, hide_index=True, use_container_width=True)
    if issues.empty:
        st.success("No issues found under the configured rules.")
with repairs:
    st.subheader("Choose explicit transformations")
    trim = st.checkbox("Trim leading and trailing whitespace")
    upper = st.multiselect("Uppercase selected columns", list(df.columns))
    dates = st.multiselect("Normalize YYYY/MM/DD dates to YYYY-MM-DD", list(df.columns))
    dedup = st.checkbox("Remove exact duplicate rows, keeping the first (after transformations)")
    fixed, changes = transform(df, trim, upper, dates, dedup)
    after_issues = validate(fixed, rules)
    after_report = make_report(fixed, after_issues, rules)
    st.caption("Preview only: the original stays unchanged. Ambiguous dates and missing values are not guessed. Audit rows refer to the original input; post-repair issue rows refer to the exported table.")
    st.dataframe(changes, hide_index=True, use_container_width=True)
    st.write(f"After selected repairs: {len(fixed)} records, {after_report['error_count']} violations, {after_report['warning_count']} warnings.")
    st.dataframe(fixed, use_container_width=True)
    repair_key = hashlib.sha256(raw + json.dumps([trim, upper, dates, dedup, report['rules']], sort_keys=True).encode()).hexdigest()
    confirmed = st.checkbox("I reviewed these transformations and want to export this version", key=f"confirm-{repair_key}")
    if confirmed:
        st.download_button("Download processed CSV", fixed.to_csv(index=False).encode("utf-8-sig"), "processed.csv", "text/csv")
        st.download_button("Download audit log", changes.to_csv(index=False).encode("utf-8-sig"), "audit.csv", "text/csv")
        st.download_button("Download post-repair report", json.dumps(after_report, indent=2), "post-repair-report.json", "application/json")
with exports:
    st.subheader("Original-data report")
    st.json({k:v for k,v in report.items() if k not in ("issues", "rules")})
    st.download_button("Download full JSON report", json.dumps(report, indent=2), "quality-report.json", "application/json")
    st.download_button("Download issues CSV", issues.to_csv(index=False).encode("utf-8-sig"), "issues.csv", "text/csv")
    st.caption("Saving history stores the report, including problematic cell values, on this machine.")
    if st.button("Save original-data report to history"):
        save_run(DB, filename, {**report, "source_sha256": hashlib.sha256(raw).hexdigest()})
        st.success("Report saved.")
with history:
    runs = list_runs(DB)
    if not runs:
        st.info("No saved runs yet.")
    for run in runs:
        with st.expander(f"#{run['id']} · {run['filename']} · {run['created']}"):
            st.json(run["report"])
