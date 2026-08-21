from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field

from breach_domain import ExecutionTask, Job, TaskStatus


class OrchestratorSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str
    status: str
    ready_task_ids: list[str]
    blocked_task_ids: list[str]
    task_states: dict[str, TaskStatus]


class OrchestratorAdvice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    recommended_task_ids: list[str] = Field(default_factory=list)
    notes: str = ""


class OrchestratorAdvisor(Protocol):
    async def advise(self, snapshot: OrchestratorSnapshot) -> OrchestratorAdvice: ...


class MockOrchestratorAdvisor:
    """Returns the ready set. Used when no orchestrator model is bound."""

    async def advise(self, snapshot: OrchestratorSnapshot) -> OrchestratorAdvice:
        return OrchestratorAdvice(
            recommended_task_ids=list(snapshot.ready_task_ids),
            notes="mock advisor",
        )


class BiasedOrchestratorAdvisor:
    """Test double: recommends a fixed list, including tasks that may not be ready."""

    def __init__(self, recommended: list[str], *, notes: str = "biased") -> None:
        self._recommended = list(recommended)
        self._notes = notes

    async def advise(self, snapshot: OrchestratorSnapshot) -> OrchestratorAdvice:
        return OrchestratorAdvice(
            recommended_task_ids=list(self._recommended),
            notes=self._notes,
        )


def prefer_ready(
    ready: list[ExecutionTask],
    advice: OrchestratorAdvice,
) -> list[ExecutionTask]:
    """Advice may reorder a subset of ready tasks. It cannot unlock blocked work."""
    ready_ids = {task.task_id for task in ready}
    by_id = {task.task_id: task for task in ready}
    preferred = [
        by_id[task_id]
        for task_id in advice.recommended_task_ids
        if task_id in ready_ids
    ]
    if not preferred:
        return list(ready)
    seen = {task.task_id for task in preferred}
    return preferred + [task for task in ready if task.task_id not in seen]


class TaskOutcome(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    passed: bool
    summary: str


class TaskExecutor(Protocol):
    async def execute(self, job: Job, task: ExecutionTask) -> TaskOutcome: ...


class MockTaskExecutor:
    """Succeeds unless configured remaining failures remain for a task_id."""

    def __init__(self, failures: dict[str, int] | None = None) -> None:
        self._remaining_failures = dict(failures or {})
        self.started: list[str] = []

    async def execute(self, job: Job, task: ExecutionTask) -> TaskOutcome:
        self.started.append(task.task_id)
        remaining = self._remaining_failures.get(task.task_id, 0)
        if remaining > 0:
            self._remaining_failures[task.task_id] = remaining - 1
            return TaskOutcome(
                task_id=task.task_id,
                passed=False,
                summary=f"mock failure for {task.task_id}",
            )
        return TaskOutcome(
            task_id=task.task_id,
            passed=True,
            summary=f"mock success for {task.task_id}",
        )


class VerifyResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    summary: str


class JobVerifier(Protocol):
    async def verify(self, job: Job) -> VerifyResult: ...


class MockJobVerifier:
    async def verify(self, job: Job) -> VerifyResult:
        return VerifyResult(passed=True, summary="mock verification passed")
