"""Pure validation and transformation logic; no UI or persistence dependencies."""
from dataclasses import dataclass, asdict
import re
import pandas as pd


@dataclass(frozen=True)
class Rule:
    column: str
    kind: str
    severity: str = "error"
    value: str = ""


ISSUE_COLUMNS = ["row", "column", "rule", "severity", "value", "message"]
CHANGE_COLUMNS = ["row", "column", "operation", "before", "after"]


def read_csv(source, separator=","):
    # Preserve identifiers, literal NA strings and empty cells.
    return pd.read_csv(source, sep=separator, dtype=str, keep_default_na=False,
                       encoding="utf-8-sig").reset_index(drop=True)


def parse_date(value):
    value = str(value).strip()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return pd.NaT
    return pd.to_datetime(value, format="%Y-%m-%d", errors="coerce")


def course_rules():
    return [Rule("course_id", "required"), Rule("course_id", "unique"),
            Rule("course_name", "required"), Rule("provider", "required"),
            Rule("start_date", "date"), Rule("end_date", "date"),
            Rule("end_date", "date_after", value="start_date"),
            Rule("price", "required"), Rule("price", "number"),
            Rule("price", "minimum", value="0"),
            Rule("currency", "required"),
            Rule("currency", "allowed", value="USD,EUR,KZT"),
            Rule("price", "outlier", severity="warning"),
            Rule("*", "duplicate_row")]


def validate(df, rules):
    issues = []
    def add(row, rule, value, message):
        issues.append(dict(row=row, column=rule.column, rule=rule.kind,
                           severity=rule.severity, value=str(value), message=message))
    for rule in rules:
        if rule.kind == "duplicate_row":
            for i in df.index[df.duplicated(keep=False)]:
                add(int(i)+1, rule, "", "Exact duplicate record; all copies are flagged.")
            continue
        if rule.column not in df:
            add(0, rule, "", "Required schema column is missing.")
            continue
        s = df[rule.column].astype(str)
        blank = s.str.strip().eq("")
        numeric = pd.to_numeric(s, errors="coerce")
        if rule.kind == "required":
            mask, message = blank, "Required value is empty."
        elif rule.kind == "unique":
            mask, message = s.duplicated(keep=False) & ~blank, "Identifier is repeated."
        elif rule.kind == "number":
            mask = ~blank & (numeric.isna() | numeric.isin([float("inf"), -float("inf")]))
            message = "Expected a finite number."
        elif rule.kind == "minimum":
            mask, message = ~blank & (numeric < float(rule.value)), f"Must be at least {rule.value}."
        elif rule.kind == "allowed":
            allowed = [x.strip() for x in rule.value.split(",")]
            mask, message = ~blank & ~s.isin(allowed), f"Allowed values: {', '.join(allowed)}."
        elif rule.kind == "date":
            mask, message = ~blank & s.map(parse_date).isna(), "Expected a valid ISO date: YYYY-MM-DD."
        elif rule.kind == "date_after":
            if rule.value not in df:
                add(0, rule, "", f"Comparison column {rule.value} is missing.")
                continue
            mask = s.map(parse_date) < df[rule.value].map(parse_date)
            message = f"Must be on or after {rule.value}."
        elif rule.kind == "outlier":
            finite = numeric[numeric.notna() & ~numeric.isin([float("inf"), -float("inf")])]
            if len(finite) < 4:
                continue
            q1, q3 = finite.quantile([.25, .75])
            iqr = q3-q1
            if iqr == 0:
                continue
            mask = (numeric < q1-1.5*iqr) | (numeric > q3+1.5*iqr)
            message = "Outside the 1.5×IQR range; may be legitimate. Review manually."
        else:
            raise ValueError(f"Unknown rule: {rule.kind}")
        for i in df.index[mask.fillna(False)]:
            add(int(i)+1, rule, s.loc[i], message)
    return pd.DataFrame(issues, columns=ISSUE_COLUMNS)


def transform(df, trim=False, uppercase_columns=(), date_columns=(), drop_duplicates=False):
    """Return a new table and audit log. Dates accept ISO or unambiguous YYYY/MM/DD only."""
    result, changes = df.copy(deep=True), []
    def update(i, col, value, operation):
        old = result.at[i, col]
        if old != value:
            changes.append(dict(row=int(i)+1, column=col, operation=operation, before=old, after=value))
            result.at[i, col] = value
    for col in result:
        for i in result.index:
            if trim:
                update(i, col, str(result.at[i, col]).strip(), "trim")
            if col in uppercase_columns:
                update(i, col, str(result.at[i, col]).upper(), "uppercase")
            if col in date_columns:
                raw = str(result.at[i, col])
                candidate = raw.replace("/", "-") if re.fullmatch(r"\d{4}/\d{2}/\d{2}", raw) else raw
                if not pd.isna(parse_date(candidate)):
                    update(i, col, candidate, "normalize_date")
    if drop_duplicates:
        mask = result.duplicated(keep="first")
        for i in result.index[mask]:
            changes.append(dict(row=int(i)+1, column="*", operation="drop_duplicate", before=result.loc[i].to_json(), after=""))
        result = result.loc[~mask]
    return result.reset_index(drop=True), pd.DataFrame(changes, columns=CHANGE_COLUMNS)


def make_report(df, issues, rules):
    errors = issues[issues.severity.eq("error")]
    return {"rows": len(df), "columns": len(df.columns), "rules": [asdict(r) for r in rules],
            "error_count": len(errors), "warning_count": int(issues.severity.eq("warning").sum()),
            "rows_with_errors": int(errors.loc[errors.row.gt(0), "row"].nunique()),
            "schema_errors": int(errors.row.eq(0).sum()),
            "issues": issues.to_dict(orient="records"),
            "row_numbering": "1-based data records, excluding header; 0 means schema issue",
            "limitations": "Checks enforce configured rules, not factual accuracy. Outliers are warnings. Empty optional values are skipped."}
