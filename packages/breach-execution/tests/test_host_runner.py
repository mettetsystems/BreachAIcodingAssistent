from pathlib import Path

import pytest

from breach_domain import NetworkPolicy
from breach_execution import (
    CommandDeniedError,
    CommandRequest,
    CommandTimeoutError,
    HostCommandRunner,
)
from breach_workspace import WorkspaceService


@pytest.mark.asyncio
async def test_host_runner_executes_python(tmp_path: Path) -> None:
    workspaces = WorkspaceService(tmp_path / "jobs")
    workspace = workspaces.create("job-1")
    runner = HostCommandRunner(workspaces)
    result = await runner.run(
        workspace,
        CommandRequest(argv=["python", "-c", "print('ok')"], timeout_seconds=10),
        policy=NetworkPolicy(),
        local_only=True,
    )
    assert result.exit_code == 0
    assert "ok" in result.stdout
    assert result.timed_out is False


@pytest.mark.asyncio
async def test_host_runner_times_out(tmp_path: Path) -> None:
    workspaces = WorkspaceService(tmp_path / "jobs")
    workspace = workspaces.create("job-1")
    runner = HostCommandRunner(workspaces)
    with pytest.raises(CommandTimeoutError):
        await runner.run(
            workspace,
            CommandRequest(
                argv=["python", "-c", "import time; time.sleep(5)"],
                timeout_seconds=0.2,
            ),
            policy=NetworkPolicy(),
            local_only=True,
        )


@pytest.mark.asyncio
async def test_host_runner_denies_curl(tmp_path: Path) -> None:
    workspaces = WorkspaceService(tmp_path / "jobs")
    workspace = workspaces.create("job-1")
    runner = HostCommandRunner(workspaces)
    with pytest.raises(CommandDeniedError):
        await runner.run(
            workspace,
            CommandRequest(argv=["curl", "https://example.com"]),
            policy=NetworkPolicy(),
            local_only=True,
        )
