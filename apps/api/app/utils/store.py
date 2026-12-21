"""SQLite store for sessions and analysis results.

Only derived numbers are stored (skin L*a*b*, tone profile, shade matches),
never the photo. Rows older than RESULT_TTL_HOURS are deleted automatically,
and a user can delete her own result at any time (DELETE /results/{id}).

SQLite works for one server with several workers. For several servers, move
to Postgres behind the same functions.
"""
import json
import sqlite3
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any, Dict, Optional

from app.core import config

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id          TEXT PRIMARY KEY,
    status      TEXT NOT NULL,
    created_at  REAL NOT NULL,
    result_json TEXT
);
CREATE INDEX IF NOT EXISTS sessions_created_at ON sessions (created_at);
"""

_initialised: set = set()
# Purge at most once a minute rather than on every request.
_last_purge = 0.0


def _connect() -> sqlite3.Connection:
    path = config.DATABASE_PATH
    conn = sqlite3.connect(path, timeout=10)
    if path not in _initialised:
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.executescript(_SCHEMA)
        _initialised.add(path)
    return conn


def _purge_expired(conn: sqlite3.Connection) -> None:
    global _last_purge
    now = time.time()
    if now - _last_purge < 60:
        return
    _last_purge = now
    cutoff = now - config.RESULT_TTL_HOURS * 3600
    conn.execute("DELETE FROM sessions WHERE created_at < ?", (cutoff,))


def create_session() -> str:
    session_id = str(uuid.uuid4())
    with closing(_connect()) as conn, conn:
        _purge_expired(conn)
        conn.execute(
            "INSERT INTO sessions (id, status, created_at) VALUES (?, 'CREATED', ?)",
            (session_id, time.time()),
        )
    return session_id


def session_exists(session_id: str) -> bool:
    with closing(_connect()) as conn:
        row = conn.execute("SELECT 1 FROM sessions WHERE id = ?", (session_id,)).fetchone()
    return row is not None


def save_result(session_id: str, result: Dict[str, Any]) -> None:
    with closing(_connect()) as conn, conn:
        conn.execute(
            "UPDATE sessions SET status = 'ANALYSED', result_json = ? WHERE id = ?",
            (json.dumps(result), session_id),
        )


def get_result(session_id: str) -> Optional[Dict[str, Any]]:
    with closing(_connect()) as conn, conn:
        _purge_expired(conn)
        row = conn.execute(
            "SELECT result_json, created_at FROM sessions WHERE id = ?", (session_id,)
        ).fetchone()
    if row is None or row[0] is None:
        return None
    if row[1] < time.time() - config.RESULT_TTL_HOURS * 3600:
        return None
    return json.loads(row[0])


def delete_session(session_id: str) -> bool:
    with closing(_connect()) as conn, conn:
        cur = conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    return cur.rowcount > 0
