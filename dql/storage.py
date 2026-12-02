import json
import sqlite3
from pathlib import Path
from datetime import datetime, timezone


def connect(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, created TEXT, filename TEXT, report TEXT)")
    return conn


def save_run(path, filename, report):
    with connect(path) as conn:
        conn.execute("INSERT INTO runs (created, filename, report) VALUES (?, ?, ?)",
                     (datetime.now(timezone.utc).isoformat(), filename, json.dumps(report)))


def list_runs(path):
    with connect(path) as conn:
        rows = conn.execute("SELECT id, created, filename, report FROM runs ORDER BY id DESC LIMIT 100").fetchall()
    return [dict(id=r[0], created=r[1], filename=r[2], report=json.loads(r[3])) for r in rows]
