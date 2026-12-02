# Data Quality Lab

A local-first Streamlit application for rule-based CSV validation and auditable repair. Built around an education-course catalog, with an editable rule profile for other datasets.

## Quick start

Requires Python 3.12 (the tested version). From this directory:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Open the local URL printed by Streamlit. The sample dataset is selected automatically. No API keys or paid services are needed.

## Features

- UTF-8 CSV input (comma, semicolon, tab), preserving leading-zero IDs and literal `NA` values.
- Editable required, unique, finite-number, minimum, allowed-values, ISO-date and date-order rules.
- Exact duplicate detection and separate IQR outlier warnings.
- Record-level findings and schema errors, without an arbitrary aggregate quality score.
- Preview whitespace trimming, selected-column uppercasing, unambiguous date normalization and exact deduplication.
- Explicit confirmation before processed-file export; original input remains unchanged.
- Download original/post-repair JSON reports, issue CSVs, processed CSV and audit CSV.
- Explicitly saved SQLite run history with source SHA-256 and rule configuration.

## Five-minute demo

1. Launch with sample data and inspect the overview.
2. Find the negative price, reversed dates, missing provider and duplicate records.
3. Inspect the unusually high price: it is a warning, not a proven error.
4. In Repair preview, enable trimming, uppercase `currency`, normalize `start_date`, and remove duplicates.
5. Review the cell-level log and remaining violations. Confirm and download the exports.
6. Save the original report and inspect Run history.

## Architecture

```text
CSV bytes -> text-preserving reader -> rule engine -> issue table / JSON report
                                   -> selected transformations -> audit log
                                                              -> revalidation
Streamlit interface -> explicit report save -> SQLite history
```

`dql/engine.py` contains validation and transformations without UI dependencies. `dql/storage.py` owns persistence. `app.py` coordinates the interface. `examples/` contains a fictional demonstration dataset; it is not scraped university data.

## Validation semantics

- Record numbers are 1-based, excluding the header; 0 denotes a schema error. They are record positions, not physical file lines in multiline CSVs.
- Optional blank values skip type/range checks; add `required` to reject them.
- Date validation accepts strictly `YYYY-MM-DD`. Normalization additionally accepts valid `YYYY/MM/DD`. Locale-ambiguous dates are never guessed.
- Duplicate checks flag every member. Repair retains the first identical row after selected transformations. Conflicting IDs are not merged.
- A report counts issues separately from affected rows. Schema errors are counted separately.
- Outliers use 1.5×IQR with at least four finite values and nonzero IQR. This heuristic can miss anomalies and flag valid observations.
- Repair audit positions refer to the original data. Post-repair report positions refer to the processed table.

## Tests and experiment

```powershell
.venv\Scripts\python -m pytest -q
.venv\Scripts\python benchmark.py
```

Tests cover leading zeros, legitimate zero prices, optional blanks, infinite values, invalid/ambiguous dates, schema failures, duplicate handling, non-mutating and idempotent repairs, SQLite persistence and the Streamlit demo flow.

The deterministic benchmark creates 10,000 synthetic records and injects 300 known violations across three categories. It reports precision, recall and elapsed validation time. Results measure only this controlled experiment, not arbitrary real-world data. See `docs/benchmark-results.json` for the recorded run.

## Scope and limitations

This MVP enforces configured rules; it does not establish factual accuracy. It does not impute missing data, infer locale-sensitive values, perform semantic deduplication, or train machine learning models. CSV uploads are capped at 20 MB; this is an in-memory prototype, not a large-data platform. Minimum and numeric checks use pandas numeric conversion and are not intended for exact financial arithmetic.

History stores reports including problematic cell values in `data/history.sqlite`; source files are not persisted. The file is excluded from Git. Run locally for private data. A hosted deployment would require access control and retention decisions. Do not publish personal datasets. Spreadsheet applications may interpret untrusted CSV values as formulas; review untrusted exports before opening in spreadsheet software.

## Portfolio use

Document your own contributions, measured results and limitations. Add screenshots and genuine user feedback after testing with a real analyst. Do not present the fictional dataset as a university deployment or this synthetic benchmark as real-world accuracy. See `docs/CASE_STUDY.md` for the initial project narrative.

Before uploading, run tests and check `git status` to ensure databases, environments and private data are excluded. No remote repository is configured by this project.
