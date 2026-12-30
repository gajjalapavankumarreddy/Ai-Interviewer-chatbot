import json
import sqlite3
from pathlib import Path
from datetime import datetime

DB_PATH = Path(__file__).parent / "interviews.db"

def _connect():
    return sqlite3.connect(DB_PATH)

def save_session(config, messages, evaluations, report):
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS interviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                role TEXT,
                mode TEXT,
                overall_score INTEGER,
                payload TEXT NOT NULL
            )
        """)
        payload = json.dumps({
            "config": config, "messages": messages,
            "evaluations": evaluations, "report": report
        })
        conn.execute(
            "INSERT INTO interviews (created_at, role, mode, overall_score, payload) VALUES (?, ?, ?, ?, ?)",
            (datetime.now().isoformat(timespec="seconds"), config.get("role"),
             config.get("mode"), report.get("overall_score", 0), payload)
        )

def load_recent_sessions(limit=10):
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS interviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                role TEXT,
                mode TEXT,
                overall_score INTEGER,
                payload TEXT NOT NULL
            )
        """)
        rows = conn.execute(
            "SELECT created_at, role, mode, overall_score FROM interviews ORDER BY id DESC LIMIT ?",
            (limit,)
        ).fetchall()
    return [
        {"Date": row[0], "Role": row[1], "Interview": row[2], "Score": row[3]}
        for row in rows
    ]
