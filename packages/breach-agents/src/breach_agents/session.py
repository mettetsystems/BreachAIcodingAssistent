from __future__ import annotations

from uuid import uuid4

from breach_domain import AgentAssignment, ExecutionTask, Job, ModelRole, TaskStatus
from breach_models import ChatMessage, ModelClient

DEFAULT_TOKEN_BUDGET = 8_000


class AgentSession:
    """One task's conversation. The coder client is shared across sessions."""

    def __init__(
        self,
        assignment: AgentAssignment,
        coder: ModelClient,
        *,
        messages: list[ChatMessage] | None = None,
    ) -> None:
        self.assignment = assignment
        self.coder = coder
        self.messages = list(messages or [])


class AgentPool:
    """Many logical agents, one coder endpoint."""

    def __init__(self, coder: ModelClient, *, token_budget: int = DEFAULT_TOKEN_BUDGET) -> None:
        self.coder = coder
        self.token_budget = token_budget
        self.sessions: list[AgentSession] = []

    def open(
        self, job: Job, task: ExecutionTask, *, role: ModelRole = ModelRole.CODER
    ) -> AgentSession:
        assignment = AgentAssignment(
            agent_id=f"agt_{uuid4().hex[:8]}",
            task_id=task.task_id,
            job_id=job.job_id,
            role=role,
            status=TaskStatus.RUNNING,
            token_budget=self.token_budget,
        )
        session = AgentSession(assignment, self.coder)
        self.sessions.append(session)
        return session
