from pathlib import Path

import pytest

from breach_domain import EventType, JobStatus, NetworkPolicy
from breach_execution import (
    CommandDeniedError,
    CommandRequest,
    ExecutionService,
    HostCommandRunner,
    MockCommandRunner,
)
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)
from breach_workspace import WorkspaceService, provision_workspace


def _jobs() -> JobService:
    return JobService(MemoryJobRepository(), MemoryEventRepository(), MemoryStorageHealth())


async def _ready_job(tmp_path: Path) -> tuple[JobService, WorkspaceService, str]:
    jobs = _jobs()
    await jobs.create_job("Health API", job_id="job-1")
    await jobs.transition("job-1", JobStatus.PROMPT_IMPORTED)
    await jobs.transition("job-1", JobStatus.VALIDATED)
    await jobs.transition("job-1", JobStatus.PLANNING)
    await jobs.transition("job-1", JobStatus.PLAN_CREATED)
    workspaces = WorkspaceService(tmp_path / "jobs")
    await provision_workspace(jobs, workspaces, "job-1")
    return jobs, workspaces, "job-1"


@pytest.mark.asyncio
async def test_run_python_and_pytest(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _ready_job(tmp_path)
    workspace = workspaces.get(job_id)
    workspaces.create_file(
        workspace,
        "test_health.py",
        "def test_ok():\n    assert True\n",
    )
    service = ExecutionService(
        jobs,
        workspaces,
        HostCommandRunner(workspaces),
        NetworkPolicy(),
        local_only=True,
    )
    command = await service.run_command(
        job_id, CommandRequest(argv=["python", "-c", "print('ok')"])
    )
    assert command.exit_code == 0
    tests = await service.run_tests(job_id, timeout_seconds=30)
    assert tests.passed is True
    stored = await service.get_test_result(job_id)
    assert stored.passed is True
    events = await jobs.list_events(job_id)
    types = {event.event_type for event in events}
    assert EventType.COMMAND_STARTED in types
    assert EventType.TEST_COMPLETED in types


@pytest.mark.asyncio
async def test_denied_command_is_audited(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _ready_job(tmp_path)
    service = ExecutionService(
        jobs,
        workspaces,
        MockCommandRunner(),
        NetworkPolicy(),
        local_only=True,
    )
    with pytest.raises(CommandDeniedError):
        await service.run_command(job_id, CommandRequest(argv=["curl", "https://example.com"]))
    events = await jobs.list_events(job_id)
    assert any(event.event_type is EventType.COMMAND_DENIED for event in events)
