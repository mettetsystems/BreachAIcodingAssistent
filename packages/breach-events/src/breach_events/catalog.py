from datetime import datetime
from uuid import uuid4

from breach_domain import AuditEvent, EventType, Job, JobStatus

STATUS_EVENT_TYPES: dict[JobStatus, EventType] = {
    JobStatus.CREATED: EventType.JOB_CREATED,
    JobStatus.PROMPT_IMPORTED: EventType.PROMPT_IMPORTED,
    JobStatus.QUEUED: EventType.JOB_QUEUED,
    JobStatus.PLANNING: EventType.PLANNING_STARTED,
    JobStatus.PLAN_CREATED: EventType.PLAN_CREATED,
    JobStatus.REPAIRING: EventType.REPAIR_STARTED,
    JobStatus.PAUSED: EventType.JOB_PAUSED,
    JobStatus.COMPLETED: EventType.JOB_COMPLETED,
    JobStatus.FAILED: EventType.JOB_FAILED,
    JobStatus.CANCELLED: EventType.JOB_CANCELLED,
}


def new_event_id() -> str:
    return f"evt_{uuid4().hex[:12]}"


def event_type_for_status(status: JobStatus) -> EventType:
    return STATUS_EVENT_TYPES.get(status, EventType.JOB_STATUS_CHANGED)


def audit_event_for_transition(
    job: Job,
    *,
    previous: JobStatus,
    timestamp: datetime,
    message: str | None = None,
) -> AuditEvent:
    event_type = event_type_for_status(job.status)
    text = message or f"{previous.value} -> {job.status.value}"
    return AuditEvent(
        event_id=new_event_id(),
        event_type=event_type,
        timestamp=timestamp,
        message=text,
        job_id=job.job_id,
        payload={
            "previous_status": previous.value,
            "status": job.status.value,
            **({"prompt_id": job.prompt_id} if job.prompt_id else {}),
        },
    )


def audit_event_for_create(job: Job, *, timestamp: datetime) -> AuditEvent:
    return AuditEvent(
        event_id=new_event_id(),
        event_type=EventType.JOB_CREATED,
        timestamp=timestamp,
        message=f"job created: {job.title}",
        job_id=job.job_id,
        payload={"status": job.status.value},
    )


def audit_event_for_recovery(job: Job, *, timestamp: datetime) -> AuditEvent:
    paused_from = job.paused_from.value if job.paused_from is not None else None
    return AuditEvent(
        event_id=new_event_id(),
        event_type=EventType.JOB_RECOVERED,
        timestamp=timestamp,
        message="in-flight job paused after restart",
        job_id=job.job_id,
        payload={
            "paused_from": paused_from,
            "status": job.status.value,
        },
    )
