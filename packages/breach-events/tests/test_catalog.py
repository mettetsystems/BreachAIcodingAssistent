from datetime import UTC, datetime

from breach_domain import EventType, Job, JobStatus
from breach_events import (
    audit_event_for_create,
    audit_event_for_recovery,
    audit_event_for_transition,
    event_type_for_status,
)


def test_transition_event_maps_known_statuses() -> None:
    assert event_type_for_status(JobStatus.PLANNING) is EventType.PLANNING_STARTED
    assert event_type_for_status(JobStatus.EXECUTING) is EventType.JOB_STATUS_CHANGED


def test_create_and_transition_events_are_observable() -> None:
    now = datetime.now(UTC)
    job = Job(job_id="job-1", title="Health API", created_at=now, updated_at=now)
    created = audit_event_for_create(job, timestamp=now)
    assert created.event_type is EventType.JOB_CREATED
    moved = job.model_copy(update={"status": JobStatus.PROMPT_IMPORTED})
    event = audit_event_for_transition(
        moved, previous=JobStatus.CREATED, timestamp=now
    )
    assert event.event_type is EventType.PROMPT_IMPORTED
    assert event.payload["previous_status"] == "CREATED"


def test_recovery_event_records_paused_from() -> None:
    now = datetime.now(UTC)
    job = Job(
        job_id="job-1",
        title="Health API",
        status=JobStatus.PAUSED,
        paused_from=JobStatus.EXECUTING,
        created_at=now,
        updated_at=now,
    )
    event = audit_event_for_recovery(job, timestamp=now)
    assert event.event_type is EventType.JOB_RECOVERED
    assert event.payload["paused_from"] == "EXECUTING"
