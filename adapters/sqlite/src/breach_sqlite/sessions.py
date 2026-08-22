from __future__ import annotations

import asyncio

from breach_domain import CodingSession
from breach_sqlite.codec import session_from_row, session_to_params
from breach_sqlite.database import SqliteDatabase


class SqliteSessionRepository:
    def __init__(self, database: SqliteDatabase) -> None:
        self._db = database

    async def get(self, session_id: str) -> CodingSession | None:
        def _get() -> CodingSession | None:
            with self._db.lock:
                row = self._db.connection.execute(
                    "SELECT * FROM sessions WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
            return session_from_row(row) if row is not None else None

        return await asyncio.to_thread(_get)

    async def save(self, session: CodingSession) -> None:
        def _save() -> None:
            with self._db.lock:
                self._db.connection.execute(
                    """
                    INSERT INTO sessions (
                        session_id, title, created_at, updated_at,
                        latest_job_id, iteration_count, archived
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(session_id) DO UPDATE SET
                        title = excluded.title,
                        created_at = excluded.created_at,
                        updated_at = excluded.updated_at,
                        latest_job_id = excluded.latest_job_id,
                        iteration_count = excluded.iteration_count,
                        archived = excluded.archived
                    """,
                    session_to_params(session),
                )
                self._db.connection.commit()

        await asyncio.to_thread(_save)

    async def list_sessions(self, *, limit: int = 50, include_archived: bool = False) -> list[CodingSession]:
        def _list() -> list[CodingSession]:
            with self._db.lock:
                if include_archived:
                    rows = self._db.connection.execute(
                        "SELECT * FROM sessions ORDER BY updated_at DESC LIMIT ?",
                        (limit,),
                    ).fetchall()
                else:
                    rows = self._db.connection.execute(
                        """
                        SELECT * FROM sessions
                        WHERE archived = 0
                        ORDER BY updated_at DESC LIMIT ?
                        """,
                        (limit,),
                    ).fetchall()
            return [session_from_row(row) for row in rows]

        return await asyncio.to_thread(_list)
