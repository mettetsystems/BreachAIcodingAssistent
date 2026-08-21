from pathlib import Path

import pytest

from breach_domain import JobStatus
from breach_sqlite import open_sqlite_stores
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)


async def _exercise(service: JobService) -> None:
    job = await service.create_job("Health API")
    moved = await service.transition(job.job_id, JobStatus.PROMPT_IMPORTED)
    assert moved.status is JobStatus.PROMPT_IMPORTED
    events = await service.list_events(job.job_id)
    assert len(events) == 2


@pytest.mark.asyncio
async def test_memory_backend_satisfies_ports() -> None:
    await _exercise(
        JobService(
            MemoryJobRepository(),
            MemoryEventRepository(),
            MemoryStorageHealth(),
        )
    )


@pytest.mark.asyncio
async def test_sqlite_backend_satisfies_ports(tmp_path: Path) -> None:
    stores = open_sqlite_stores(tmp_path / "breach.sqlite")
    try:
        await _exercise(stores.job_service())
    finally:
        stores.close()
