from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

from breach_sqlite.schema import SCHEMA


def _migrate(connection: sqlite3.Connection) -> None:
    columns = {row[1] for row in connection.execute("PRAGMA table_info(jobs)")}
    if "prompt_id" not in columns:
        connection.execute("ALTER TABLE jobs ADD COLUMN prompt_id TEXT")
    if "orchestration_json" not in columns:
        connection.execute("ALTER TABLE jobs ADD COLUMN orchestration_json TEXT")
    if "queued_at" not in columns:
        connection.execute("ALTER TABLE jobs ADD COLUMN queued_at TEXT")
    if "auto_run" not in columns:
        connection.execute("ALTER TABLE jobs ADD COLUMN auto_run INTEGER NOT NULL DEFAULT 0")
    if "session_id" not in columns:
        connection.execute("ALTER TABLE jobs ADD COLUMN session_id TEXT")
    if "parent_job_id" not in columns:
        connection.execute("ALTER TABLE jobs ADD COLUMN parent_job_id TEXT")
    if "iteration" not in columns:
        connection.execute("ALTER TABLE jobs ADD COLUMN iteration INTEGER NOT NULL DEFAULT 1")
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            latest_job_id TEXT,
            iteration_count INTEGER NOT NULL DEFAULT 0,
            archived INTEGER NOT NULL DEFAULT 0
        )
        """
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_jobs_session ON jobs(session_id)"
    )
    connection.execute(
        "CREATE INDEX IF NOT EXISTS idx_sessions_updated ON sessions(updated_at)"
    )


class SqliteDatabase:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            mode = self._conn.execute("PRAGMA journal_mode=WAL").fetchone()
            if str(mode[0]).lower() != "wal":
                raise RuntimeError(f"failed to enable SQLite WAL: {mode[0]}")
            self._conn.execute("PRAGMA foreign_keys=ON")
            self._conn.execute("PRAGMA busy_timeout=5000")
            self._conn.executescript(SCHEMA)
            _migrate(self._conn)
            self._conn.commit()

    @property
    def connection(self) -> sqlite3.Connection:
        return self._conn

    @property
    def lock(self) -> threading.Lock:
        return self._lock

    def journal_mode(self) -> str:
        with self._lock:
            row = self._conn.execute("PRAGMA journal_mode").fetchone()
            return str(row[0]).lower()

    def ping(self) -> bool:
        with self._lock:
            self._conn.execute("SELECT 1")
            return True

    def close(self) -> None:
        with self._lock:
            self._conn.close()
