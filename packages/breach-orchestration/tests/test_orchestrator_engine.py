from pathlib import Path

import pytest

from breach_domain import EventType, JobStatus, TaskStatus
from breach_orchestration import (
    BiasedOrchestratorAdvisor,
    MockTaskExecutor,
    OrchestrationNotReadyError,
    Orchestrator,
    RepairPolicy,
    Scheduler,
)
from breach_planning import golden_health_plan
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)
from breach_workspace import WorkspaceService


def _jobs() -> JobService:
    return JobService(MemoryJobRepository(), MemoryEventRepository(), MemoryStorageHealth())


async def _planned(tmp_path: Path) -> tuple[JobService, WorkspaceService, str]:
    jobs = _jobs()
    await jobs.create_job("Health API", job_id="job-1")
    await jobs.transition("job-1", JobStatus.PROMPT_IMPORTED)
    await jobs.transition("job-1", JobStatus.VALIDATED)
    await jobs.transition("job-1", JobStatus.PLANNING)
    await jobs.set_plan("job-1", golden_health_plan())
    await jobs.transition("job-1", JobStatus.PLAN_CREATED)
    return jobs, WorkspaceService(tmp_path / "jobs"), "job-1"


def _engine(
    jobs: JobService,
    workspaces: WorkspaceService,
    *,
    executor: MockTaskExecutor | None = None,
    advisor: BiasedOrchestratorAdvisor | None = None,
    max_concurrency: int = 2,
    max_repairs: int = 3,
) -> Orchestrator:
    return Orchestrator(
        jobs,
        workspaces,
        scheduler=Scheduler(max_concurrency),
        policy=RepairPolicy(max_repairs),
        executor=executor or MockTaskExecutor(),
        advisor=advisor,
    )


@pytest.mark.asyncio
async def test_golden_path_reaches_completed(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _planned(tmp_path)
    executor = MockTaskExecutor()
    job = await _engine(jobs, workspaces, executor=executor).run(job_id)
    assert job.status is JobStatus.COMPLETED
    assert set(job.task_states) == {"scaffold", "tests", "docs"}
    assert all(status is TaskStatus.COMPLETED for status in job.task_states.values())
    assert executor.started[0] == "scaffold"
    assert set(executor.started[1:]) == {"tests", "docs"}
    events = await jobs.list_events(job_id)
    types = {event.event_type for event in events}
    assert EventType.TASK_STARTED in types
    assert EventType.TASK_COMPLETED in types
    assert EventType.JOB_COMPLETED in types


@pytest.mark.asyncio
async def test_advice_cannot_unlock_blocked_tasks(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _planned(tmp_path)
    executor = MockTaskExecutor()
    await _engine(
        jobs,
        workspaces,
        executor=executor,
        advisor=BiasedOrchestratorAdvisor(["docs", "tests"]),
    ).run(job_id)
    assert executor.started[0] == "scaffold"


@pytest.mark.asyncio
async def test_repair_then_success(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _planned(tmp_path)
    executor = MockTaskExecutor(failures={"tests": 2})
    job = await _engine(jobs, workspaces, executor=executor).run(job_id)
    assert job.status is JobStatus.COMPLETED
    assert job.repair_counts["tests"] == 2
    events = await jobs.list_events(job_id)
    assert any(event.event_type is EventType.REPAIR_STARTED for event in events)


@pytest.mark.asyncio
async def test_repair_limit_fails_job(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _planned(tmp_path)
    executor = MockTaskExecutor(failures={"tests": 4})
    job = await _engine(jobs, workspaces, executor=executor, max_repairs=3).run(job_id)
    assert job.status is JobStatus.FAILED
    assert job.task_states["tests"] is TaskStatus.FAILED


@pytest.mark.asyncio
async def test_not_ready_before_plan(tmp_path: Path) -> None:
    jobs = _jobs()
    await jobs.create_job("Health API", job_id="job-1")
    with pytest.raises(OrchestrationNotReadyError):
        await _engine(jobs, WorkspaceService(tmp_path / "jobs")).run("job-1")
