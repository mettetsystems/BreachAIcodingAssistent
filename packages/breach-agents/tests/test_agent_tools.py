from pathlib import Path

import pytest

from breach_agents import dispatch_tools
from breach_storage import (
    JobService,
    MemoryEventRepository,
    MemoryJobRepository,
    MemoryStorageHealth,
)
from breach_workspace import WorkspaceService


@pytest.mark.asyncio
async def test_write_file_and_ignore_escape(tmp_path: Path) -> None:
    jobs = JobService(MemoryJobRepository(), MemoryEventRepository(), MemoryStorageHealth())
    job = await jobs.create_job("Health API", job_id="job-1")
    workspaces = WorkspaceService(tmp_path / "jobs")
    workspace = workspaces.create("job-1")
    await jobs.set_workspace("job-1", "job-1")
    changed = await dispatch_tools(
        job,
        workspace,
        workspaces,
        [
            {"name": "write_file", "path": "app/main.py", "content": "ok"},
            {"name": "write_file", "path": "../escape.txt", "content": "nope"},
            {"name": "rm", "path": "app/main.py"},
        ],
        jobs=jobs,
    )
    assert "app/main.py" in changed
    assert workspaces.read_file(workspace, "app/main.py") == "ok"
    assert not (tmp_path / "escape.txt").exists()
