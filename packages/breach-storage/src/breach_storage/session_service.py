from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol
from uuid import uuid4

from breach_domain import CodingSession, EventType, Job
from breach_storage.job_service import JobService


class SessionRepository(Protocol):
    async def get(self, session_id: str) -> CodingSession | None: ...

    async def save(self, session: CodingSession) -> None: ...

    async def list_sessions(
        self, *, limit: int = 50, include_archived: bool = False
    ) -> list[CodingSession]: ...


class SessionNotFoundError(LookupError):
    def __init__(self, session_id: str) -> None:
        self.session_id = session_id
        super().__init__(f"session not found: {session_id}")


def new_session_id(now: datetime | None = None) -> str:
    stamp = (now or datetime.now(UTC)).strftime("%Y%m%d")
    return f"sess_{stamp}_{uuid4().hex[:8]}"


class SessionService:
    """Local durable coding sessions. Jobs are iterations under a session."""

    def __init__(self, sessions: SessionRepository, jobs: JobService) -> None:
        self._sessions = sessions
        self._jobs = jobs

    async def get(self, session_id: str) -> CodingSession:
        session = await self._sessions.get(session_id)
        if session is None:
            raise SessionNotFoundError(session_id)
        return session

    async def list_sessions(
        self, *, limit: int = 50, include_archived: bool = False
    ) -> list[CodingSession]:
        return await self._sessions.list_sessions(
            limit=limit, include_archived=include_archived
        )

    async def create(self, title: str, *, session_id: str | None = None) -> CodingSession:
        now = datetime.now(UTC)
        session = CodingSession(
            session_id=session_id or new_session_id(now),
            title=title,
            created_at=now,
            updated_at=now,
            latest_job_id=None,
            iteration_count=0,
            archived=False,
        )
        await self._sessions.save(session)
        return session

    async def ensure_for_job(self, job: Job) -> tuple[CodingSession, Job]:
        if job.session_id:
            session = await self.get(job.session_id)
            return session, job
        session = await self.create(job.title)
        linked = await self._jobs.attach_session(
            job.job_id,
            session_id=session.session_id,
            iteration=1,
            parent_job_id=None,
        )
        session = await self._touch(session, linked)
        await self._jobs.record_event(
            linked.job_id,
            EventType.SESSION_CREATED,
            f"session {session.session_id}",
            payload={"session_id": session.session_id, "iteration": linked.iteration},
        )
        return session, linked

    async def record_job(self, job: Job) -> CodingSession:
        if job.session_id is None:
            session, linked = await self.ensure_for_job(job)
            return await self._touch(session, linked)
        session = await self.get(job.session_id)
        return await self._touch(session, job)

    async def list_jobs(self, session_id: str) -> list[Job]:
        await self.get(session_id)
        jobs = await self._jobs.list_jobs(limit=200)
        matched = [job for job in jobs if job.session_id == session_id]
        return sorted(matched, key=lambda job: (job.iteration, job.created_at))

    async def archive(self, session_id: str) -> CodingSession:
        session = await self.get(session_id)
        now = datetime.now(UTC)
        updated = session.model_copy(update={"archived": True, "updated_at": now})
        await self._sessions.save(updated)
        return updated

    async def _touch(self, session: CodingSession, job: Job) -> CodingSession:
        now = datetime.now(UTC)
        iteration_count = max(session.iteration_count, job.iteration)
        updated = session.model_copy(
            update={
                "latest_job_id": job.job_id,
                "iteration_count": iteration_count,
                "updated_at": now,
                "title": session.title or job.title,
            }
        )
        await self._sessions.save(updated)
        return updated
