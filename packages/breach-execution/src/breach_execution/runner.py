from __future__ import annotations

import asyncio
import time
from typing import Protocol

from breach_domain import NetworkPolicy, Workspace
from breach_execution.env import resolve_argv, sanitized_env
from breach_execution.errors import CommandDeniedError, CommandTimeoutError
from breach_execution.policy import assert_command_allowed, effective_network_mode
from breach_execution.schemas import CommandRequest, CommandResult
from breach_workspace import WorkspaceService


class CommandRunner(Protocol):
    async def run(
        self,
        workspace: Workspace,
        request: CommandRequest,
        *,
        policy: NetworkPolicy,
        local_only: bool,
    ) -> CommandResult: ...


class MockCommandRunner:
    """Deterministic runner for policy tests. Does not spawn a process."""

    def __init__(self, result: CommandResult | None = None) -> None:
        self.calls: list[CommandRequest] = []
        self._result = result

    async def run(
        self,
        workspace: Workspace,
        request: CommandRequest,
        *,
        policy: NetworkPolicy,
        local_only: bool,
    ) -> CommandResult:
        assert_command_allowed(
            request.argv, policy, request.purpose, local_only=local_only
        )
        self.calls.append(request)
        if self._result is not None:
            return self._result
        return CommandResult(
            argv=list(request.argv),
            exit_code=0,
            stdout="ok\n",
            stderr="",
            timed_out=False,
            duration_ms=0,
        )


class HostCommandRunner:
    """Runs allowlisted argv in the job project directory. Never uses a shell."""

    def __init__(self, workspaces: WorkspaceService, *, output_limit: int = 65_536) -> None:
        self._workspaces = workspaces
        self._output_limit = output_limit

    async def run(
        self,
        workspace: Workspace,
        request: CommandRequest,
        *,
        policy: NetworkPolicy,
        local_only: bool,
    ) -> CommandResult:
        assert_command_allowed(
            request.argv, policy, request.purpose, local_only=local_only
        )
        cwd = self._workspaces.layout(workspace).project
        argv = resolve_argv(request.argv)
        network = effective_network_mode(policy, request.purpose, local_only=local_only)
        env = sanitized_env(network_disabled=network == "disabled")
        started = time.perf_counter()
        try:
            proc = await asyncio.create_subprocess_exec(
                *argv,
                cwd=str(cwd),
                env=env,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
            )
        except OSError as exc:
            raise CommandDeniedError(f"failed to start command: {request.argv[0]}") from exc
        try:
            stdout_b, stderr_b = await asyncio.wait_for(
                proc.communicate(), timeout=request.timeout_seconds
            )
        except TimeoutError as exc:
            proc.kill()
            await proc.wait()
            raise CommandTimeoutError(
                f"command timed out after {request.timeout_seconds}s"
            ) from exc
        duration_ms = int((time.perf_counter() - started) * 1000)
        return CommandResult(
            argv=list(request.argv),
            exit_code=proc.returncode if proc.returncode is not None else 1,
            stdout=_clip(stdout_b.decode("utf-8", errors="replace"), self._output_limit),
            stderr=_clip(stderr_b.decode("utf-8", errors="replace"), self._output_limit),
            timed_out=False,
            duration_ms=duration_ms,
        )


def _clip(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + "\n...[truncated]\n"
