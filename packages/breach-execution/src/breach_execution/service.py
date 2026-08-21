from __future__ import annotations

from datetime import UTC, datetime

from breach_domain import EventType, NetworkPolicy, Workspace
from breach_execution.errors import CommandDeniedError, CommandTimeoutError, ExecutionError
from breach_execution.patch import apply_unified_diff
from breach_execution.runner import CommandRunner
from breach_execution.schemas import CommandRequest, CommandResult, TestResult
from breach_storage import JobService
from breach_workspace import WorkspaceService, require_workspace

TEST_RESULT_NAME = "test_result.json"


class ExecutionService:
    """Workspace-scoped tools. Models do not choose argv outside the allowlist."""

    def __init__(
        self,
        jobs: JobService,
        workspaces: WorkspaceService,
        runner: CommandRunner,
        policy: NetworkPolicy,
        *,
        local_only: bool,
    ) -> None:
        self._jobs = jobs
        self._workspaces = workspaces
        self._runner = runner
        self._policy = policy
        self._local_only = local_only

    async def run_command(self, job_id: str, request: CommandRequest) -> CommandResult:
        _job, workspace = await require_workspace(self._jobs, self._workspaces, job_id)
        await self._jobs.record_event(
            job_id,
            EventType.COMMAND_STARTED,
            f"run {request.argv[0]}",
            payload={"argv": request.argv, "purpose": request.purpose},
        )
        try:
            result = await self._runner.run(
                workspace,
                request,
                policy=self._policy,
                local_only=self._local_only,
            )
        except CommandDeniedError as exc:
            await self._jobs.record_event(
                job_id,
                EventType.COMMAND_DENIED,
                str(exc),
                payload={"argv": request.argv},
            )
            raise
        except CommandTimeoutError as exc:
            await self._jobs.record_event(
                job_id,
                EventType.COMMAND_COMPLETED,
                str(exc),
                payload={"argv": request.argv, "timed_out": True},
            )
            raise
        await self._jobs.record_event(
            job_id,
            EventType.COMMAND_COMPLETED,
            f"exit {result.exit_code}",
            payload={
                "argv": request.argv,
                "exit_code": result.exit_code,
                "timed_out": result.timed_out,
            },
        )
        return result

    async def run_tests(self, job_id: str, *, timeout_seconds: float = 60) -> TestResult:
        _job, workspace = await require_workspace(self._jobs, self._workspaces, job_id)
        await self._jobs.record_event(job_id, EventType.TEST_STARTED, "pytest")
        request = CommandRequest(
            argv=[
                "pytest",
                "-q",
                "--noconftest",
                "--rootdir=.",
                "-o",
                "addopts=",
                "-o",
                "testpaths=",
            ],
            timeout_seconds=timeout_seconds,
            purpose="testing",
        )
        try:
            result = await self.run_command(job_id, request)
        except CommandTimeoutError as exc:
            test = TestResult(
                passed=False,
                exit_code=124,
                summary=str(exc),
                stdout="",
                stderr=str(exc),
                timed_out=True,
                duration_ms=int(timeout_seconds * 1000),
            )
            self._write_test_result(workspace, test)
            await self._jobs.record_event(
                job_id,
                EventType.TEST_COMPLETED,
                "timed out",
                payload={"passed": False, "timed_out": True},
            )
            return test
        test = TestResult(
            passed=result.exit_code == 0,
            exit_code=result.exit_code,
            summary="passed" if result.exit_code == 0 else "failed",
            stdout=result.stdout,
            stderr=result.stderr,
            timed_out=result.timed_out,
            duration_ms=result.duration_ms,
        )
        self._write_test_result(workspace, test)
        await self._jobs.record_event(
            job_id,
            EventType.TEST_COMPLETED,
            test.summary,
            payload={"passed": test.passed, "exit_code": test.exit_code},
        )
        return test

    async def get_test_result(self, job_id: str) -> TestResult:
        _job, workspace = await require_workspace(self._jobs, self._workspaces, job_id)
        return self.read_test_result(workspace)

    def read_test_result(self, workspace: Workspace) -> TestResult:
        path = self._workspaces.layout(workspace).artifacts / TEST_RESULT_NAME
        if not path.is_file():
            raise ExecutionError("no test result recorded")
        return TestResult.model_validate_json(path.read_text(encoding="utf-8"))

    async def apply_patch(self, job_id: str, diff: str) -> list[str]:
        _job, workspace = await require_workspace(self._jobs, self._workspaces, job_id)
        project = self._workspaces.layout(workspace).project
        changed = apply_unified_diff(project, diff)
        now = datetime.now(UTC)
        for relative in changed:
            await self._jobs.record_event(
                job_id,
                EventType.FILE_MODIFIED,
                f"patched {relative}",
                timestamp=now,
                payload={"path": relative, "tool": "apply_patch"},
            )
        return changed

    def _write_test_result(self, workspace: Workspace, result: TestResult) -> None:
        path = self._workspaces.layout(workspace).artifacts / TEST_RESULT_NAME
        path.write_text(result.model_dump_json(indent=2), encoding="utf-8")
