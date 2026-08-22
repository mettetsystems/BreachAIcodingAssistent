from __future__ import annotations

import asyncio

from breach_domain import Job, JobStatus
from breach_sqlite.codec import job_from_row, job_to_params
from breach_sqlite.database import SqliteDatabase


class SqliteJobRepository:
    def __init__(self, database: SqliteDatabase) -> None:
        self._db = database

    async def get(self, job_id: str) -> Job | None:
        def _get() -> Job | None:
            with self._db.lock:
                row = self._db.connection.execute(
                    "SELECT * FROM jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
            return job_from_row(row) if row is not None else None

        return await asyncio.to_thread(_get)

    async def save(self, job: Job) -> None:
        def _save() -> None:
            with self._db.lock:
                self._db.connection.execute(
                    """
                    INSERT INTO jobs (
                        job_id, title, status, created_at, updated_at,
                        workspace_id, paused_from, prompt_id, plan_json, orchestration_json,
                        queued_at, auto_run, session_id, parent_job_id, iteration
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(job_id) DO UPDATE SET
                        title = excluded.title,
                        status = excluded.status,
                        created_at = excluded.created_at,
                        updated_at = excluded.updated_at,
                        workspace_id = excluded.workspace_id,
                        paused_from = excluded.paused_from,
                        prompt_id = excluded.prompt_id,
                        plan_json = excluded.plan_json,
                        orchestration_json = excluded.orchestration_json,
                        queued_at = excluded.queued_at,
                        auto_run = excluded.auto_run,
                        session_id = excluded.session_id,
                        parent_job_id = excluded.parent_job_id,
                        iteration = excluded.iteration
                    """,
                    job_to_params(job),
                )
                self._db.connection.commit()

        await asyncio.to_thread(_save)

    async def list_jobs(self, *, limit: int = 50) -> list[Job]:
        def _list() -> list[Job]:
            with self._db.lock:
                rows = self._db.connection.execute(
                    "SELECT * FROM jobs ORDER BY updated_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            return [job_from_row(row) for row in rows]

        return await asyncio.to_thread(_list)

    async def list_by_statuses(self, statuses: frozenset[JobStatus]) -> list[Job]:
        if not statuses:
            return []

        def _list() -> list[Job]:
            placeholders = ",".join("?" for _ in statuses)
            values = tuple(status.value for status in statuses)
            with self._db.lock:
                rows = self._db.connection.execute(
                    f"SELECT * FROM jobs WHERE status IN ({placeholders})",  # noqa: S608
                    values,
                ).fetchall()
            return [job_from_row(row) for row in rows]

        return await asyncio.to_thread(_list)
