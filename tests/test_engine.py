import io
import pandas as pd
from dql.engine import Rule, read_csv, validate, transform, make_report
from dql.storage import save_run, list_runs


def test_csv_preserves_identifiers_and_literal_na():
    df = read_csv(io.StringIO("id,name\n001,NA\n002,\n"))
    assert df.iloc[0].tolist() == ["001", "NA"]
    assert df.iloc[1]['name'] == ""


def test_optional_blanks_zero_and_infinity():
    df = pd.DataFrame({"price": ["", "0", "-1", "free", "inf"]})
    issues = validate(df, [Rule("price", "number"), Rule("price", "minimum", value="0")])
    assert set(zip(issues.row, issues.rule)) == {(3, "minimum"), (4, "number"), (5, "number")}


def test_dates_are_strict_and_compare_valid_values_only():
    df = pd.DataFrame({"start": ["2026-02-01"]*4,
                       "end": ["2026-02-30", "03/04/2026", "2026-01-01", "2026-02-01"]})
    issues = validate(df, [Rule("end", "date"), Rule("end", "date_after", value="start")])
    assert set(zip(issues.row, issues.rule)) == {(1,"date"),(2,"date"),(3,"date_after")}


def test_all_duplicate_members_and_schema_errors():
    df = pd.DataFrame({"id": ["a", "a", "b"]})
    rules = [Rule("id", "unique"), Rule("missing", "required")]
    issues = validate(df, rules)
    report = make_report(df, issues, rules)
    assert report['rows_with_errors'] == 2
    assert report['schema_errors'] == 1
    assert report['error_count'] == 3


def test_repairs_preserve_original_and_audit_removed_record():
    original = pd.DataFrame({"id": [" a ", "a"], "date": ["2026/01/01"]*2, "currency": ["usd", "USD"]})
    snapshot = original.copy(deep=True)
    fixed, audit = transform(original, True, ["currency"], ["date"], True)
    pd.testing.assert_frame_equal(original, snapshot)
    assert fixed.to_dict('records') == [{"id":"a", "date":"2026-01-01", "currency":"USD"}]
    assert audit[audit.operation.eq("drop_duplicate")].row.tolist() == [2]
    again, log = transform(fixed, True, ["currency"], ["date"], True)
    pd.testing.assert_frame_equal(fixed, again)
    assert log.empty


def test_ambiguous_date_is_not_modified():
    df = pd.DataFrame({"date": ["03/04/2026", "2026/02/30"]})
    fixed, audit = transform(df, date_columns=["date"])
    pd.testing.assert_frame_equal(df, fixed)
    assert audit.empty


def test_outliers_are_warnings():
    df = pd.DataFrame({"price": ["10", "11", "12", "13", "1000"]})
    issues = validate(df, [Rule("price", "outlier", "warning")])
    assert issues.row.tolist() == [5]
    assert make_report(df, issues, [])['error_count'] == 0


def test_sqlite_roundtrip(tmp_path):
    path = tmp_path / 'history.sqlite'
    save_run(path, "test.csv", {"rows": 3, "issues": []})
    assert list_runs(path)[0]['report']['rows'] == 3
