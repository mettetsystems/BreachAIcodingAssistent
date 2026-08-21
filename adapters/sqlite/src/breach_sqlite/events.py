from __future__ import annotations

import asyncio

from breach_domain import AuditEvent
from breach_sqlite.codec import event_from_row, event_to_params
from breach_sqlite.database import SqliteDatabase


class SqliteEventRepository:
    def __init__(self, database: SqliteDatabase) -> None:
        self._db = database

    async def append(self, event: AuditEvent) -> None:
        def _append() -> None:
            with self._db.lock:
                self._db.connection.execute(
                    """
                    INSERT INTO events (
                        event_id, event_type, timestamp, message,
                        job_id, task_id, payload_json
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    event_to_params(event),
                )
                self._db.connection.commit()

        await asyncio.to_thread(_append)

    async def list_for_job(self, job_id: str) -> list[AuditEvent]:
        def _list() -> list[AuditEvent]:
            with self._db.lock:
                rows = self._db.connection.execute(
                    """
                    SELECT * FROM events
                    WHERE job_id = ?
                    ORDER BY timestamp ASC
                    """,
                    (job_id,),
                ).fetchall()
            return [event_from_row(row) for row in rows]

        return await asyncio.to_thread(_list)

    async def list_recent(self, *, limit: int = 100) -> list[AuditEvent]:
        def _list() -> list[AuditEvent]:
            with self._db.lock:
                rows = self._db.connection.execute(
                    """
                    SELECT * FROM events
                    ORDER BY timestamp DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()
            return [event_from_row(row) for row in reversed(rows)]

        return await asyncio.to_thread(_list)
