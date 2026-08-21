from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from breach_domain import (
    AuditEvent,
    EventType,
    ExecutionPlan,
    Job,
    JobStatus,
    RuntimeConfiguration,
    TaskStatus,
)


def parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value)


def dump_datetime(value: datetime) -> str:
    return value.isoformat()


def job_from_row(row: Any) -> Job:
    plan = None
    if row["plan_json"]:
        plan = ExecutionPlan.model_validate(json.loads(row["plan_json"]))
    paused_from = None
    if row["paused_from"]:
        paused_from = JobStatus(row["paused_from"])
    task_states: dict[str, TaskStatus] = {}
    repair_counts: dict[str, int] = {}
    try:
        raw_orchestration = row["orchestration_json"]
    except (KeyError, IndexError):
        raw_orchestration = None
    if raw_orchestration:
        body = json.loads(raw_orchestration)
        task_states = {
            key: TaskStatus(value) for key, value in (body.get("task_states") or {}).items()
        }
        repair_counts = {
            key: int(value) for key, value in (body.get("repair_counts") or {}).items()
        }
    return Job(
        job_id=row["job_id"],
        title=row["title"],
        status=JobStatus(row["status"]),
        created_at=parse_datetime(row["created_at"]),
        updated_at=parse_datetime(row["updated_at"]),
        workspace_id=row["workspace_id"],
        paused_from=paused_from,
        prompt_id=row["prompt_id"],
        plan=plan,
        task_states=task_states,
        repair_counts=repair_counts,
    )


def job_to_params(job: Job) -> tuple[object, ...]:
    plan_json = json.dumps(job.plan.model_dump(mode="json")) if job.plan else None
    paused_from = job.paused_from.value if job.paused_from is not None else None
    orchestration_json = json.dumps(
        {
            "task_states": {key: value.value for key, value in job.task_states.items()},
            "repair_counts": job.repair_counts,
        }
    )
    return (
        job.job_id,
        job.title,
        job.status.value,
        dump_datetime(job.created_at),
        dump_datetime(job.updated_at),
        job.workspace_id,
        paused_from,
        job.prompt_id,
        plan_json,
        orchestration_json,
    )


def event_from_row(row: Any) -> AuditEvent:
    payload = json.loads(row["payload_json"]) if row["payload_json"] else {}
    return AuditEvent(
        event_id=row["event_id"],
        event_type=EventType(row["event_type"]),
        timestamp=parse_datetime(row["timestamp"]),
        message=row["message"],
        job_id=row["job_id"],
        task_id=row["task_id"],
        payload=payload,
    )


def event_to_params(event: AuditEvent) -> tuple[object, ...]:
    return (
        event.event_id,
        event.event_type.value,
        dump_datetime(event.timestamp),
        event.message,
        event.job_id,
        event.task_id,
        json.dumps(event.payload),
    )


def runtime_from_json(raw: str) -> RuntimeConfiguration:
    return RuntimeConfiguration.model_validate(json.loads(raw))
