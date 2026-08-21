from pathlib import Path

import pytest

from breach_domain import EventType, JobStatus
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)
from breach_workspace import WorkspaceNotReadyError, WorkspaceService, provision_workspace


def _jobs() -> JobService:
    return JobService(MemoryJobRepository(), MemoryEventRepository(), MemoryStorageHealth())


@pytest.mark.asyncio
async def test_provision_after_plan(tmp_path: Path) -> None:
    jobs = _jobs()
    await jobs.create_job("Health API", job_id="job-1")
    await jobs.transition("job-1", JobStatus.PROMPT_IMPORTED)
    await jobs.transition("job-1", JobStatus.VALIDATED)
    await jobs.transition("job-1", JobStatus.PLANNING)
    await jobs.transition("job-1", JobStatus.PLAN_CREATED)
    job = await provision_workspace(jobs, WorkspaceService(tmp_path / "jobs"), "job-1")
    assert job.workspace_id == "job-1"
    assert (tmp_path / "jobs" / "job-1" / "project").is_dir()
    events = await jobs.list_events("job-1")
    assert any(event.event_type is EventType.WORKSPACE_CREATED for event in events)


@pytest.mark.asyncio
async def test_provision_before_plan_rejected(tmp_path: Path) -> None:
    jobs = _jobs()
    await jobs.create_job("Health API", job_id="job-1")
    with pytest.raises(WorkspaceNotReadyError):
        await provision_workspace(jobs, WorkspaceService(tmp_path / "jobs"), "job-1")
