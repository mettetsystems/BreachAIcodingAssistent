from pathlib import Path

import pytest

from breach_agents import CodingAgentExecutor, GoldenPathCoder, GoldenPathReviewer, ScriptedReviewer
from breach_domain import JobStatus
from breach_models import MockModelClient
from breach_orchestration import RepairPolicy, Scheduler
from breach_orchestration.engine import Orchestrator
from breach_planning import golden_health_plan
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)
from breach_workspace import WorkspaceService, provision_workspace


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
    workspaces = WorkspaceService(tmp_path / "jobs")
    await provision_workspace(jobs, workspaces, "job-1")
    return jobs, workspaces, "job-1"


@pytest.mark.asyncio
async def test_golden_executor_writes_expected_files(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _planned(tmp_path)
    coder = GoldenPathCoder()
    executor = CodingAgentExecutor(
        jobs, workspaces, coder, GoldenPathReviewer(), max_review_rounds=3
    )
    job = await jobs.get(job_id)
    plan = job.plan
    assert plan is not None
    for task in plan.tasks:
        outcome = await executor.execute(job, task)
        assert outcome.passed is True
    workspace = workspaces.get(job_id)
    files = workspaces.list_project_files(workspace)
    assert "app/main.py" in files
    assert "tests/test_health.py" in files
    assert "README.md" in files
    assert executor.coder is coder
    assert len(executor.assignments) == 3
    assert all(item.job_id == job_id for item in executor.assignments)
    log = workspaces.layout(workspace).artifacts / "agent_log.jsonl"
    assert log.is_file()


@pytest.mark.asyncio
async def test_sessions_share_coder_across_tasks(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _planned(tmp_path)
    coder = GoldenPathCoder()
    executor = CodingAgentExecutor(jobs, workspaces, coder, GoldenPathReviewer())
    job = await jobs.get(job_id)
    assert job.plan is not None
    await executor.execute(job, job.plan.tasks[0])
    await executor.execute(job, job.plan.tasks[1])
    assert executor.pool.sessions[0].coder is executor.pool.sessions[1].coder is coder


@pytest.mark.asyncio
async def test_review_reject_requests_another_pass(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _planned(tmp_path)
    coder = GoldenPathCoder()
    executor = CodingAgentExecutor(
        jobs,
        workspaces,
        coder,
        ScriptedReviewer([False, True]),
        max_review_rounds=3,
    )
    job = await jobs.get(job_id)
    assert job.plan is not None
    outcome = await executor.execute(job, job.plan.tasks[0])
    assert outcome.passed is True
    assert len(coder.calls) == 2


@pytest.mark.asyncio
async def test_missing_files_fail_when_coder_emits_nothing(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _planned(tmp_path)
    executor = CodingAgentExecutor(
        jobs, workspaces, MockModelClient(text="ok"), GoldenPathReviewer()
    )
    job = await jobs.get(job_id)
    assert job.plan is not None
    outcome = await executor.execute(job, job.plan.tasks[0])
    assert outcome.passed is False
    assert "missing" in outcome.summary


@pytest.mark.asyncio
async def test_orchestrator_golden_agents_complete(tmp_path: Path) -> None:
    jobs, workspaces, job_id = await _planned(tmp_path)
    executor = CodingAgentExecutor(
        jobs, workspaces, GoldenPathCoder(), GoldenPathReviewer()
    )
    orch = Orchestrator(
        jobs,
        workspaces,
        scheduler=Scheduler(2),
        policy=RepairPolicy(3),
        executor=executor,
    )
    job = await orch.run(job_id)
    assert job.status is JobStatus.COMPLETED
    files = workspaces.list_project_files(workspaces.get(job_id))
    assert "app/main.py" in files
    assert "README.md" in files
