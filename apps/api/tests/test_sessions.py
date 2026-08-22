from pathlib import Path

from fastapi.testclient import TestClient

from breach_api.main import create_app
from breach_config import AppConfig, MockPathProvider
from breach_domain import RuntimeProfile
from breach_prompts import ManualPromptSource
from breach_reporting import render_session_handoff, write_handoff_artifact
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemorySessionRepository,
    MemoryStorageHealth,
    SessionService,
)
from breach_workspace import WorkspaceService


def _app(tmp_path: Path):
    jobs = JobService(
        MemoryJobRepository(),
        MemoryEventRepository(),
        MemoryStorageHealth(),
    )
    sessions = SessionService(MemorySessionRepository(), jobs)
    prompts = ManualPromptSource()
    workspaces = WorkspaceService(tmp_path / "jobs")
    config = AppConfig(
        profile=RuntimeProfile.CPU,
        local_only=True,
        models={},
        gpu_role_mapping={},
        queue_worker_enabled=False,
    )
    return create_app(
        config=config,
        path_provider=MockPathProvider(tmp_path / "Documents"),
        job_service=jobs,
        session_service=sessions,
        prompt_store=prompts,
        workspace_service=workspaces,
    ), jobs, sessions, prompts, workspaces


def test_create_job_attaches_session(tmp_path: Path) -> None:
    client = TestClient(_app(tmp_path)[0])
    job = client.post("/jobs", json={"title": "Health API"}).json()
    assert job["session_id"]
    assert job["iteration"] == 1
    sessions = client.get("/sessions").json()
    assert len(sessions) == 1
    assert sessions[0]["session_id"] == job["session_id"]


def test_iterate_copies_project_and_imports_handoff(tmp_path: Path) -> None:
    app, jobs, sessions, _prompts, workspaces = _app(tmp_path)
    client = TestClient(app)

    created = client.post(
        "/prompts/manual",
        json={"title": "Health API", "optimized_prompt": "Build a FastAPI /health endpoint."},
    ).json()
    started = client.post(f"/prompts/{created['prompt_id']}/jobs", json={}).json()
    job = started["job"]
    session_id = job["session_id"]
    assert session_id

    workspace = workspaces.create(job["job_id"])
    layout = workspaces.layout(workspace)
    (layout.project / "main.py").write_text("print('ok')\n", encoding="utf-8")
    markdown = render_session_handoff(
        session_id=session_id,
        job_id=job["job_id"],
        title=job["title"],
        iteration=1,
        initial_prompt="Build a FastAPI /health endpoint.",
        working_notes="Plan: scaffold health API. Tasks: create app; add tests.",
        files=["main.py"],
    )
    write_handoff_artifact(layout, markdown)

    import asyncio

    async def _link() -> None:
        await jobs.set_workspace(job["job_id"], workspace.workspace_id)
        stored = await jobs.get(job["job_id"])
        await sessions.record_job(stored)

    asyncio.run(_link())

    response = client.post(
        f"/sessions/{session_id}/iterate",
        json={"objective": "Add /readyz"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    next_job = body["job"]
    assert next_job["iteration"] == 2
    assert next_job["parent_job_id"] == job["job_id"]
    assert next_job["session_id"] == session_id
    assert "Add /readyz" in body["prompt"]["optimized_prompt"]
    assert "Prior Session Handoff" in body["prompt"]["optimized_prompt"]
    assert "Build a FastAPI /health endpoint." in body["prompt"]["optimized_prompt"]

    seeded = workspaces.get(next_job["job_id"])
    assert (workspaces.layout(seeded).project / "main.py").read_text(encoding="utf-8") == "print('ok')\n"
    assert (workspaces.layout(seeded).artifacts / "SESSION_HANDOFF.imported.md").is_file()


def test_handoff_render_truncates_and_keeps_prompt(tmp_path: Path) -> None:
    markdown = render_session_handoff(
        session_id="sess_1",
        job_id="job_1",
        title="Demo",
        iteration=1,
        initial_prompt="Original prompt text",
        working_notes="x" * 5000,
        files=["a.py"],
    )
    assert "Original prompt text" in markdown
    assert "Working Notes" in markdown
    assert "chain-of-thought" in markdown.lower() or "chain of thought" in markdown.lower()
    assert "…" in markdown or len(markdown) < 6000
