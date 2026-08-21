from __future__ import annotations

from typing import Any

from breach_agents.context import assemble_context
from breach_agents.log import append_agent_log
from breach_agents.parse import extract_json_object
from breach_agents.session import DEFAULT_TOKEN_BUDGET, AgentPool, AgentSession
from breach_agents.tools import dispatch_tools
from breach_domain import AgentAssignment, ExecutionTask, Job, ModelRole, TaskStatus, Workspace
from breach_execution import ExecutionService
from breach_models import ChatMessage, ModelClient, ModelRequest
from breach_orchestration import TaskOutcome
from breach_storage import JobService
from breach_workspace import WorkspaceService, require_workspace

CODER_SYSTEM = (
    "You are a coding agent. Reply with JSON only: "
    '{"tools":[{"name":"write_file","path":"relative","content":"..."}],"summary":"..."}. '
    "Allowed tools: list_files, read_file, create_file, write_file, apply_patch. "
    "Never request a shell. Stay inside the job project directory."
)
REVIEWER_SYSTEM = (
    "You review coding-agent output. Reply with JSON only: "
    '{"approved":true,"notes":"..."}. You cannot change job state.'
)


class CodingAgentExecutor:
    """TaskExecutor: shared coder client, review loop, expected-files/tests decide."""

    def __init__(
        self,
        jobs: JobService,
        workspaces: WorkspaceService,
        coder: ModelClient,
        reviewer: ModelClient,
        *,
        execution: ExecutionService | None = None,
        max_review_rounds: int = 3,
        token_budget: int = DEFAULT_TOKEN_BUDGET,
    ) -> None:
        if max_review_rounds < 0:
            raise ValueError("max_review_rounds must be >= 0")
        self._jobs = jobs
        self._workspaces = workspaces
        self._execution = execution
        self._reviewer = reviewer
        self._max_review_rounds = max_review_rounds
        self.pool = AgentPool(coder, token_budget=token_budget)

    @property
    def coder(self) -> ModelClient:
        return self.pool.coder

    @property
    def assignments(self) -> list[AgentAssignment]:
        return [session.assignment for session in self.pool.sessions]

    async def execute(self, job: Job, task: ExecutionTask) -> TaskOutcome:
        _job, workspace = await require_workspace(self._jobs, self._workspaces, job.job_id)
        session = self.pool.open(job, task)
        notes = ""
        rounds = max(1, self._max_review_rounds)
        for attempt in range(rounds):
            context = assemble_context(
                self._workspaces,
                workspace,
                task,
                char_budget=self.pool.token_budget,
            )
            if notes:
                context = f"{context}\nREVIEW_NOTES={notes}"
            session.messages.append(ChatMessage(role="user", content=context))
            response = await self.coder.generate(
                ModelRequest(
                    messages=[
                        ChatMessage(role="system", content=CODER_SYSTEM),
                        *session.messages,
                    ]
                )
            )
            session.messages.append(ChatMessage(role="assistant", content=response.text))
            append_agent_log(
                self._workspaces,
                workspace,
                {
                    "agent_id": session.assignment.agent_id,
                    "task_id": task.task_id,
                    "role": ModelRole.CODER.value,
                    "event": "generate",
                    "attempt": attempt,
                },
            )
            tools = _tools_from(response.text)
            await dispatch_tools(
                job,
                workspace,
                self._workspaces,
                tools,
                jobs=self._jobs,
                execution=self._execution,
            )
            approved, notes = await self._review(session, task, response.text)
            append_agent_log(
                self._workspaces,
                workspace,
                {
                    "agent_id": session.assignment.agent_id,
                    "task_id": task.task_id,
                    "role": ModelRole.REVIEWER.value,
                    "event": "review",
                    "approved": approved,
                    "attempt": attempt,
                },
            )
            if approved:
                break

        missing = self._missing_expected(workspace, task)
        tests_ok, test_summary = await self._maybe_test(job, task, workspace)
        passed = not missing and tests_ok
        session.assignment = session.assignment.model_copy(
            update={"status": TaskStatus.COMPLETED if passed else TaskStatus.FAILED}
        )
        summary = _outcome_summary(passed, missing, tests_ok, test_summary)
        return TaskOutcome(task_id=task.task_id, passed=passed, summary=summary)

    async def _review(
        self, session: AgentSession, task: ExecutionTask, coder_text: str
    ) -> tuple[bool, str]:
        response = await self._reviewer.generate(
            ModelRequest(
                messages=[
                    ChatMessage(role="system", content=REVIEWER_SYSTEM),
                    ChatMessage(
                        role="user",
                        content=f"TASK_ID={task.task_id}\nCODER_JSON={coder_text[:4000]}",
                    ),
                ]
            )
        )
        try:
            data = extract_json_object(response.text)
        except (ValueError, TypeError):
            return True, "reviewer fallback approve"
        approved = bool(data.get("approved", True))
        notes = str(data.get("notes", ""))
        return approved, notes

    def _missing_expected(self, workspace: Workspace, task: ExecutionTask) -> list[str]:
        present = set(self._workspaces.list_project_files(workspace))
        return [path for path in task.expected_files if path not in present]

    async def _maybe_test(
        self, job: Job, task: ExecutionTask, workspace: Workspace
    ) -> tuple[bool, str]:
        files = self._workspaces.list_project_files(workspace)
        has_tests = any(
            name.startswith("tests/") or name.startswith("test_") for name in files
        )
        if not has_tests or not task.suggested_tests or self._execution is None:
            return True, ""
        result = await self._execution.run_tests(job.job_id, timeout_seconds=30)
        if result.passed:
            return True, result.summary
        return False, result.summary or "tests failed"


def _tools_from(text: str) -> list[dict[str, Any]]:
    try:
        data = extract_json_object(text)
    except (ValueError, TypeError):
        return []
    raw = data.get("tools", [])
    if not isinstance(raw, list):
        return []
    return [item for item in raw if isinstance(item, dict)]


def _outcome_summary(
    passed: bool, missing: list[str], tests_ok: bool, test_summary: str
) -> str:
    if passed:
        return "ok"
    parts: list[str] = []
    if missing:
        parts.append(f"missing {','.join(missing)}")
    if not tests_ok and test_summary:
        parts.append(test_summary)
    return "; ".join(parts) or "failed"
