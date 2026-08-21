import pytest

from breach_domain import EventType, JobStatus
from breach_planning import (
    MockPlanningRouter,
    PlanningRequest,
    PlanningValidationError,
    apply_plan,
)
from breach_prompts import ManualPromptSource, spec_from_objective
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)


@pytest.mark.asyncio
async def test_apply_plan_moves_job_to_plan_created() -> None:
    jobs = JobService(MemoryJobRepository(), MemoryEventRepository(), MemoryStorageHealth())
    prompts = ManualPromptSource()
    prompt = await prompts.add(
        "Health API",
        optimized_prompt="Create GET /health",
        spec=spec_from_objective("Create GET /health"),
        prompt_id="manual-health",
    )
    await jobs.create_job("Health API", job_id="job-1")
    await jobs.import_prompt("job-1", prompt.prompt_id)
    job, result = await apply_plan(jobs, prompts, MockPlanningRouter(), "job-1")
    assert job.status is JobStatus.PLAN_CREATED
    assert job.plan is not None
    assert job.plan.tasks[0].task_id == "scaffold"
    assert result.route.value == "mock"
    events = await jobs.list_events("job-1")
    types = [event.event_type for event in events]
    assert EventType.PLANNING_STARTED in types
    assert EventType.PLAN_CREATED in types


class _InvalidRouter:
    async def create_plan(self, request: PlanningRequest) -> None:
        raise PlanningValidationError("not a valid ExecutionPlan")


@pytest.mark.asyncio
async def test_invalid_plan_marks_job_failed() -> None:
    jobs = JobService(MemoryJobRepository(), MemoryEventRepository(), MemoryStorageHealth())
    prompts = ManualPromptSource()
    prompt = await prompts.add(
        "Health API",
        optimized_prompt="Create GET /health",
        spec=spec_from_objective("Create GET /health"),
        prompt_id="manual-health",
    )
    await jobs.create_job("Health API", job_id="job-1")
    await jobs.import_prompt("job-1", prompt.prompt_id)
    with pytest.raises(PlanningValidationError):
        await apply_plan(jobs, prompts, _InvalidRouter(), "job-1")
    stored = await jobs.get("job-1")
    assert stored.status is JobStatus.FAILED
    assert stored.plan is None

