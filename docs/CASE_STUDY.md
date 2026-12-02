# Project case study

## Problem and intended user

An analyst receives course-catalog CSVs and needs to identify missing fields, conflicting IDs and inconsistent values before producing a report. The initial scenario is illustrative; user interviews and an external pilot have not yet been conducted.

## Product decisions

1. Use explicit editable rules rather than claim automatic understanding of the dataset.
2. Preserve original strings to avoid destroying IDs or converting literal NA values to nulls.
3. Separate proven rule violations from statistical warnings.
4. Require a preview and confirmation for repair exports.
5. Store run history only on explicit request, with configuration and source hash for traceability.

## Acceptance criteria

- A sample CSV can be checked, repaired and exported without credentials.
- Every finding identifies a rule, column and record (or schema-level issue).
- Invalid prices are detected while zero-priced courses remain valid.
- Ambiguous dates remain unchanged.
- Repairs leave the source table unchanged and produce an audit trail.
- Reports distinguish issue count, affected records and warnings.
- The experiment has known ground truth and reproducible inputs.

## Evidence and limits

Automated tests and a synthetic injection benchmark provide initial engineering evidence. They do not establish usability, business impact, or effectiveness on unseen datasets. No time savings or adoption numbers are claimed.

## Next evaluation

Ask 2–3 prospective users to identify errors in the sample with and without the app; record task completion, misunderstandings and suggestions with their consent. Evaluate a separate openly licensed dataset and manually review a sample of findings. Document false positives and revise rules without changing the final evaluation sample.
