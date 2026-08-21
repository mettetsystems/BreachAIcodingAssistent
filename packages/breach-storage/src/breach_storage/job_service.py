from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

from breach_domain import (
    AuditEvent,
    EventType,
    ExecutionPlan,
    Job,
    JobStateMachine,
    JobStatus,
    TaskStatus,
)
from breach_events import (
    audit_event_for_create,
    audit_event_for_recovery,
    audit_event_for_transition,
    new_event_id,
)
from breach_storage.ports import EventRepository, JobRepository, StorageHealth

IN_FLIGHT_STATUSES = frozenset(
    {
        JobStatus.PLANNING,
        JobStatus.PLAN_CREATED,
        JobStatus.ORCHESTRATING,
        JobStatus.EXECUTING,
        JobStatus.VERIFYING,
        JobStatus.REPAIRING,
    }
)


class JobNotFoundError(LookupError):
    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"job not found: {job_id}")


class JobNotPausedError(ValueError):
    def __init__(self, job_id: str, status: JobStatus) -> None:
        self.job_id = job_id
        self.status = status
        super().__init__(f"job {job_id} is {status.value}, not PAUSED")


def new_job_id(now: datetime | None = None) -> str:
    stamp = (now or datetime.now(UTC)).strftime("%Y-%m-%d")
    return f"{stamp}_{uuid4().hex[:6]}"


class JobService:
    """Persists jobs. The state machine is authoritative; models do not write status."""

    def __init__(
        self,
        jobs: JobRepository,
        events: EventRepository,
        health: StorageHealth | None = None,
    ) -> None:
        self._jobs = jobs
        self._events = events
        self._health = health

    async def ping(self) -> bool:
        if self._health is None:
            return True
        return await self._health.ping()

    async def get(self, job_id: str) -> Job:
        job = await self._jobs.get(job_id)
        if job is None:
            raise JobNotFoundError(job_id)
        return job

    async def list_jobs(self, *, limit: int = 50) -> list[Job]:
        return await self._jobs.list_jobs(limit=limit)

    async def list_events(self, job_id: str) -> list[AuditEvent]:
        await self.get(job_id)
        return await self._events.list_for_job(job_id)

    async def create_job(self, title: str, *, job_id: str | None = None) -> Job:
        now = datetime.now(UTC)
        job = Job(
            job_id=job_id or new_job_id(now),
            title=title,
            status=JobStatus.CREATED,
            created_at=now,
            updated_at=now,
        )
        await self._jobs.save(job)
        await self._events.append(audit_event_for_create(job, timestamp=now))
        return job

    async def import_prompt(self, job_id: str, prompt_id: str) -> Job:
        job = await self.get(job_id)
        previous = job.status
        new_status = JobStateMachine.transition(previous, JobStatus.PROMPT_IMPORTED)
        now = datetime.now(UTC)
        updated = job.model_copy(
            update={
                "status": new_status,
                "prompt_id": prompt_id,
                "updated_at": now,
            }
        )
        await self._jobs.save(updated)
        await self._events.append(
            audit_event_for_transition(
                updated,
                previous=previous,
                timestamp=now,
                message=f"imported prompt {prompt_id}",
            )
        )
        return updated

    async def transition(
        self,
        job_id: str,
        target: JobStatus,
        *,
        message: str | None = None,
    ) -> Job:
        job = await self.get(job_id)
        previous = job.status
        new_status = JobStateMachine.transition(previous, target)
        now = datetime.now(UTC)
        paused_from = job.paused_from
        if new_status is JobStatus.PAUSED:
            paused_from = previous
        elif previous is JobStatus.PAUSED:
            paused_from = None
        updated = job.model_copy(
            update={
                "status": new_status,
                "paused_from": paused_from,
                "updated_at": now,
            }
        )
        await self._jobs.save(updated)
        await self._events.append(
            audit_event_for_transition(
                updated, previous=previous, timestamp=now, message=message
            )
        )
        return updated

    async def resume(self, job_id: str) -> Job:
        job = await self.get(job_id)
        if job.status is not JobStatus.PAUSED:
            raise JobNotPausedError(job_id, job.status)
        target = job.paused_from or JobStatus.ORCHESTRATING
        return await self.transition(job_id, target, message="resumed")

    async def set_plan(self, job_id: str, plan: ExecutionPlan) -> Job:
        job = await self.get(job_id)
        now = datetime.now(UTC)
        updated = job.model_copy(update={"plan": plan, "updated_at": now})
        await self._jobs.save(updated)
        return updated

    async def set_progress(
        self,
        job_id: str,
        task_states: dict[str, TaskStatus],
        repair_counts: dict[str, int],
    ) -> Job:
        job = await self.get(job_id)
        now = datetime.now(UTC)
        updated = job.model_copy(
            update={
                "task_states": dict(task_states),
                "repair_counts": dict(repair_counts),
                "updated_at": now,
            }
        )
        await self._jobs.save(updated)
        return updated

    async def set_workspace(self, job_id: str, workspace_id: str) -> Job:
        job = await self.get(job_id)
        now = datetime.now(UTC)
        updated = job.model_copy(update={"workspace_id": workspace_id, "updated_at": now})
        await self._jobs.save(updated)
        await self.record_event(
            job_id,
            EventType.WORKSPACE_CREATED,
            f"workspace {workspace_id}",
            timestamp=now,
            payload={"workspace_id": workspace_id},
        )
        return updated

    async def record_event(
        self,
        job_id: str,
        event_type: EventType,
        message: str,
        *,
        timestamp: datetime | None = None,
        payload: dict[str, Any] | None = None,
        task_id: str | None = None,
    ) -> AuditEvent:
        job = await self.get(job_id)
        event = AuditEvent(
            event_id=new_event_id(),
            event_type=event_type,
            timestamp=timestamp or datetime.now(UTC),
            message=message,
            job_id=job.job_id,
            task_id=task_id,
            payload=payload or {},
        )
        await self._events.append(event)
        return event

    async def recover_in_flight(self) -> list[Job]:
        recovered: list[Job] = []
        for job in await self._jobs.list_by_statuses(IN_FLIGHT_STATUSES):
            now = datetime.now(UTC)
            paused = JobStateMachine.transition(job.status, JobStatus.PAUSED)
            updated = job.model_copy(
                update={
                    "status": paused,
                    "paused_from": job.status,
                    "updated_at": now,
                }
            )
            await self._jobs.save(updated)
            await self._events.append(audit_event_for_recovery(updated, timestamp=now))
            recovered.append(updated)
        return recovered
