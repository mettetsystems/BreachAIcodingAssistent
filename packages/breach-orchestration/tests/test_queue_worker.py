import asyncio

import pytest

from breach_domain import JobStatus
from breach_orchestration import (
    MockTaskExecutor,
    Orchestrator,
    OvernightQueueWorker,
    RepairPolicy,
    Scheduler,
)
from breach_planning import MockPlanningRouter
from breach_prompts import ImportedPrompt, ManualPromptSource, spec_from_objective
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)
from breach_workspace import WorkspaceService


@pytest.mark.asyncio
async def test_worker_drains_two_queued_jobs_serially(tmp_path) -> None:
    jobs = JobService(
        MemoryJobRepository(),
        MemoryEventRepository(),
        MemoryStorageHealth(),
    )
    prompts = ManualPromptSource()
    for index in (1, 2):
        prompt = ImportedPrompt(
            prompt_id=f"prompt-{index}",
            title=f"Job {index}",
            source="manual",
            spec=spec_from_objective(f"Build health API {index}"),
            optimized_prompt=f"Build a FastAPI health endpoint {index}",
        )
        await prompts.save(prompt)
        job = await jobs.create_job(prompt.title, job_id=f"job-{index}")
        await jobs.import_prompt(job.job_id, prompt.prompt_id)
        await jobs.enqueue(job.job_id)

    orchestrator = Orchestrator(
        jobs,
        WorkspaceService(tmp_path / "jobs"),
        scheduler=Scheduler(max_agent_concurrency=1),
        policy=RepairPolicy(max_task_repairs=1),
        executor=MockTaskExecutor(),
    )
    worker = OvernightQueueWorker(
        jobs,
        prompts,
        MockPlanningRouter(),
        orchestrator,
        max_job_concurrency=1,
        poll_seconds=0.05,
    )
    worker.start()
    try:
        for _ in range(80):
            first = await jobs.get("job-1")
            second = await jobs.get("job-2")
            if first.status is JobStatus.COMPLETED and second.status is JobStatus.COMPLETED:
                break
            await asyncio.sleep(0.05)
        else:
            pytest.fail(
                f"jobs did not complete: job-1={first.status} job-2={second.status}"
            )
    finally:
        await worker.stop()

    assert (await jobs.get("job-1")).auto_run is False
    assert (await jobs.get("job-2")).auto_run is False
    assert await jobs.list_queue() == []
