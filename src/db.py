"""SQLite audit log and benchmark history."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "audit.sqlite"

SCHEMA = """
CREATE TABLE IF NOT EXISTS audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    kind TEXT NOT NULL,
    subject TEXT NOT NULL,
    verdict TEXT,
    risk TEXT
);
CREATE TABLE IF NOT EXISTS benchmark_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    model TEXT,
    n INTEGER,
    accuracy REAL,
    recall REAL,
    false_alarm REAL,
    guard_catches INTEGER,
    unsafe_passes INTEGER,
    details TEXT
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _conn(path=None) -> sqlite3.Connection:
    p = Path(path) if path else DB_PATH
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def log_event(kind: str, subject: str, verdict: str | None = None, risk: str | None = None, path=None) -> None:
    with closing(_conn(path)) as c, c:
        c.execute(
            "INSERT INTO audit_log (ts, kind, subject, verdict, risk) VALUES (?, ?, ?, ?, ?)",
            (_now(), kind, subject[:500], verdict, risk),
        )


def fetch_events(limit: int = 200, path=None) -> list[dict]:
    with closing(_conn(path)) as c:
        rows = c.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def save_benchmark(metrics: dict, results: list[dict], model: str, path=None) -> None:
    with closing(_conn(path)) as c, c:
        c.execute(
            "INSERT INTO benchmark_runs (ts, model, n, accuracy, recall, false_alarm, guard_catches, unsafe_passes, details) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (_now(), model, metrics["n"], metrics["accuracy"], metrics["recall"], metrics["false_alarm"],
             metrics["guard_catches"], metrics["unsafe_passes"], json.dumps(results)),
        )


def fetch_benchmarks(path=None) -> list[dict]:
    with closing(_conn(path)) as c:
        rows = c.execute("SELECT * FROM benchmark_runs ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]
