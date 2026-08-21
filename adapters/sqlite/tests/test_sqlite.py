import sqlite3
from pathlib import Path

import pytest

from breach_domain import (
    EventType,
    ExecutionPlan,
    ExecutionTask,
    JobStatus,
    PlanningMode,
    RiskLevel,
    RuntimeConfiguration,
    RuntimeProfile,
    TaskStatus,
)
from breach_prompts import ImportedPrompt, PromptKind
from breach_prompts.spec import CodingPromptSpec, CoreTaskScope
from breach_sqlite import open_sqlite_stores


def _plan() -> ExecutionPlan:
    return ExecutionPlan(
        plan_version="1",
        summary="Health API",
        tasks=[
            ExecutionTask(
                task_id="scaffold",
                title="Scaffold",
                objective="Create FastAPI app",
                risk_level=RiskLevel.LOW,
                parallelizable=False,
            )
        ],
        final_validation=["pytest"],
    )


@pytest.mark.asyncio
async def test_wal_mode_enabled(tmp_path: Path) -> None:
    stores = open_sqlite_stores(tmp_path / "breach.sqlite")
    try:
        assert stores.database.journal_mode() == "wal"
        assert await stores.health.ping() is True
    finally:
        stores.close()


@pytest.mark.asyncio
async def test_job_roundtrip_survives_reopen(tmp_path: Path) -> None:
    path = tmp_path / "breach.sqlite"
    stores = open_sqlite_stores(path)
    service = stores.job_service()
    job = await service.create_job("Health API", job_id="job-1")
    await service.transition("job-1", JobStatus.PROMPT_IMPORTED)
    await service.set_plan("job-1", _plan())
    await service.set_progress("job-1", {"scaffold": TaskStatus.COMPLETED}, {"scaffold": 1})
    stores.close()

    stores = open_sqlite_stores(path)
    service = stores.job_service()
    try:
        loaded = await service.get("job-1")
        assert loaded.title == job.title
        assert loaded.status is JobStatus.PROMPT_IMPORTED
        assert loaded.plan is not None
        assert loaded.plan.tasks[0].task_id == "scaffold"
        assert loaded.task_states["scaffold"] is TaskStatus.COMPLETED
        assert loaded.repair_counts["scaffold"] == 1
        events = await service.list_events("job-1")
        assert events[0].event_type is EventType.JOB_CREATED
    finally:
        stores.close()


@pytest.mark.asyncio
async def test_sqlite_recovery_pauses_in_flight(tmp_path: Path) -> None:
    stores = open_sqlite_stores(tmp_path / "breach.sqlite")
    service = stores.job_service()
    try:
        await service.create_job("Health API", job_id="job-1")
        for target in (
            JobStatus.PROMPT_IMPORTED,
            JobStatus.VALIDATED,
            JobStatus.PLANNING,
        ):
            await service.transition("job-1", target)
        recovered = await service.recover_in_flight()
        assert recovered[0].status is JobStatus.PAUSED
        assert recovered[0].paused_from is JobStatus.PLANNING
    finally:
        stores.close()


@pytest.mark.asyncio
async def test_configuration_roundtrip(tmp_path: Path) -> None:
    stores = open_sqlite_stores(tmp_path / "breach.sqlite")
    try:
        runtime = RuntimeConfiguration(
            profile=RuntimeProfile.CPU,
            local_only=True,
            planning_mode=PlanningMode.LOCAL,
            max_agent_concurrency=2,
            max_task_repairs=3,
        )
        await stores.configuration.save_runtime(runtime)
        loaded = await stores.configuration.load_runtime()
        assert loaded is not None
        assert loaded.profile is RuntimeProfile.CPU
        await stores.configuration.set("schema_version", "1")
        assert await stores.configuration.get("schema_version") == "1"
    finally:
        stores.close()


@pytest.mark.asyncio
async def test_imported_prompt_roundtrip(tmp_path: Path) -> None:
    stores = open_sqlite_stores(tmp_path / "breach.sqlite")
    try:
        prompt = ImportedPrompt(
            prompt_id="health-api-abcd1234",
            title="Health API",
            source=PromptKind.MANUAL,
            spec=CodingPromptSpec(core_task_scope=CoreTaskScope(objective="Health API")),
            optimized_prompt="# Health API\n",
        )
        await stores.prompts.save(prompt)
        service = stores.job_service()
        job = await service.create_job("Health API", job_id="job-1")
        imported = await service.import_prompt(job.job_id, prompt.prompt_id)
        assert imported.prompt_id == prompt.prompt_id
        loaded = await stores.prompts.get(prompt.prompt_id)
        assert loaded is not None
        assert loaded.optimized_prompt.startswith("# Health API")
    finally:
        stores.close()


@pytest.mark.asyncio
async def test_migrates_prompt_id_column(tmp_path: Path) -> None:
    path = tmp_path / "legacy.sqlite"
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        CREATE TABLE jobs (
            job_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            status TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            workspace_id TEXT,
            paused_from TEXT,
            plan_json TEXT
        );
        """
    )
    connection.close()
    stores = open_sqlite_stores(path)
    try:
        job = await stores.job_service().create_job("Health API", job_id="job-1")
        assert job.prompt_id is None
        columns = {
            row[1] for row in stores.database.connection.execute("PRAGMA table_info(jobs)")
        }
        assert "prompt_id" in columns
    finally:
        stores.close()
