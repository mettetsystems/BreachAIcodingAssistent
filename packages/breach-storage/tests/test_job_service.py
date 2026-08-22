import pytest

from breach_domain import GOLDEN_PATH, EventType, IllegalTransitionError, JobStatus
from breach_storage import (
    JobNotFoundError,
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)


@pytest.fixture
def service() -> JobService:
    return JobService(
        MemoryJobRepository(),
        MemoryEventRepository(),
        MemoryStorageHealth(),
    )


@pytest.mark.asyncio
async def test_create_job_persists_and_emits_event(service: JobService) -> None:
    job = await service.create_job("Health API", job_id="job-1")
    assert job.status is JobStatus.CREATED
    stored = await service.get("job-1")
    assert stored.title == "Health API"
    events = await service.list_events("job-1")
    assert events[0].event_type is EventType.JOB_CREATED


@pytest.mark.asyncio
async def test_golden_path_transitions_are_persisted(service: JobService) -> None:
    job = await service.create_job("Health API", job_id="job-1")
    current = job
    for target in GOLDEN_PATH[1:]:
        current = await service.transition("job-1", target)
    assert current.status is JobStatus.COMPLETED
    events = await service.list_events("job-1")
    assert events[-1].event_type is EventType.JOB_COMPLETED


@pytest.mark.asyncio
async def test_illegal_transition_does_not_mutate(service: JobService) -> None:
    await service.create_job("Health API", job_id="job-1")
    with pytest.raises(IllegalTransitionError):
        await service.transition("job-1", JobStatus.COMPLETED)
    stored = await service.get("job-1")
    assert stored.status is JobStatus.CREATED
    events = await service.list_events("job-1")
    assert len(events) == 1


@pytest.mark.asyncio
async def test_missing_job_raises(service: JobService) -> None:
    with pytest.raises(JobNotFoundError):
        await service.get("missing")


@pytest.mark.asyncio
async def test_recover_pauses_in_flight_jobs(service: JobService) -> None:
    await service.create_job("Health API", job_id="job-1")
    for target in (
        JobStatus.PROMPT_IMPORTED,
        JobStatus.VALIDATED,
        JobStatus.PLANNING,
        JobStatus.PLAN_CREATED,
        JobStatus.ORCHESTRATING,
        JobStatus.EXECUTING,
    ):
        await service.transition("job-1", target)
    recovered = await service.recover_in_flight()
    assert len(recovered) == 1
    job = await service.get("job-1")
    assert job.status is JobStatus.PAUSED
    assert job.paused_from is JobStatus.EXECUTING
    resumed = await service.resume("job-1")
    assert resumed.status is JobStatus.EXECUTING
    assert resumed.paused_from is None
    events = await service.list_events("job-1")
    assert any(event.event_type is EventType.JOB_RECOVERED for event in events)


@pytest.mark.asyncio
async def test_import_prompt_sets_prompt_id_and_event(service: JobService) -> None:
    await service.create_job("Health API", job_id="job-1")
    job = await service.import_prompt("job-1", "health-api-abcd1234")
    assert job.status is JobStatus.PROMPT_IMPORTED
    assert job.prompt_id == "health-api-abcd1234"
    events = await service.list_events("job-1")
    assert events[-1].event_type is EventType.PROMPT_IMPORTED
    assert events[-1].payload["prompt_id"] == "health-api-abcd1234"


@pytest.mark.asyncio
async def test_enqueue_claim_fifo_and_remove(service: JobService) -> None:
    first = await service.create_job("First", job_id="job-1")
    second = await service.create_job("Second", job_id="job-2")
    await service.import_prompt(first.job_id, "p1")
    await service.import_prompt(second.job_id, "p2")
    await service.enqueue("job-1")
    await service.enqueue("job-2")
    queue = await service.list_queue()
    assert [job.job_id for job in queue] == ["job-1", "job-2"]
    claimed = await service.claim_next()
    assert claimed is not None
    assert claimed.job_id == "job-1"
    assert claimed.status is JobStatus.VALIDATED
    assert claimed.auto_run is True
    remaining = await service.list_queue()
    assert [job.job_id for job in remaining] == ["job-2"]
    removed = await service.remove_from_queue("job-2")
    assert removed.status is JobStatus.VALIDATED
    assert removed.auto_run is False
    assert await service.list_queue() == []


@pytest.mark.asyncio
async def test_requeue_auto_run_paused(service: JobService) -> None:
    await service.create_job("Overnight", job_id="job-1")
    await service.import_prompt("job-1", "p1")
    await service.enqueue("job-1")
    claimed = await service.claim_next()
    assert claimed is not None
    await service.transition("job-1", JobStatus.PLANNING)
    await service.transition("job-1", JobStatus.PLAN_CREATED)
    await service.transition("job-1", JobStatus.ORCHESTRATING)
    recovered = await service.recover_in_flight()
    assert recovered[0].status is JobStatus.PAUSED
    assert recovered[0].auto_run is True
    requeued = await service.requeue_auto_run_paused()
    assert len(requeued) == 1
    assert requeued[0].status is JobStatus.QUEUED
