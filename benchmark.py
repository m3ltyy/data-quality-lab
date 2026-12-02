"""Run from repository root: python benchmark.py. Synthetic evidence, not a real-world accuracy claim."""
import json
import time
import pandas as pd
from dql.engine import Rule, validate


def run():
    n = 10000
    df = pd.DataFrame({"id": [f"{i:06d}" for i in range(n)], "price": ["100"]*n, "date": ["2026-01-01"]*n})
    rules = [Rule("id", "required"), Rule("price", "number"), Rule("price", "minimum", value="0"), Rule("date", "date")]
    expected = set()
    for i in range(0, 100):
        df.at[i, "id"] = ""
        expected.add((i+1, "id", "required"))
    for i in range(100, 200):
        df.at[i, "price"] = "-10"
        expected.add((i+1, "price", "minimum"))
    for i in range(200, 300):
        df.at[i, "date"] = "2026-02-30"
        expected.add((i+1, "date", "date"))
    df.at[9999, "price"] = "0"  # legitimate free course
    start = time.perf_counter()
    issues = validate(df, rules)
    seconds = time.perf_counter()-start
    found = set(zip(issues.row, issues.column, issues.rule))
    tp, fp, fn = len(found & expected), len(found-expected), len(expected-found)
    return {"dataset": "synthetic, deterministic, 10,000 rows", "injected_violations": len(expected),
            "true_positives": tp, "false_positives": fp, "false_negatives": fn,
            "precision": tp/(tp+fp) if tp+fp else None, "recall": tp/(tp+fn), "seconds": round(seconds, 4),
            "scope": "Required ID, negative price, invalid ISO date. Does not measure general real-world accuracy or outlier detection."}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
