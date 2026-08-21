from __future__ import annotations

from pydantic import BaseModel, ConfigDict

from breach_domain import TaskStatus
from breach_orchestration import OrchestratorSnapshot


class TaskProgressView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str
    status: TaskStatus
    ready: bool
    repair_count: int = 0


class OrchestrationView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str
    status: str
    ready_task_ids: list[str]
    blocked_task_ids: list[str]
    tasks: list[TaskProgressView]
    notes: str = ""

    @classmethod
    def from_snapshot(
        cls,
        snapshot: OrchestratorSnapshot,
        repair_counts: dict[str, int],
        *,
        notes: str = "",
    ) -> OrchestrationView:
        ready = set(snapshot.ready_task_ids)
        tasks = [
            TaskProgressView(
                task_id=task_id,
                status=status,
                ready=task_id in ready,
                repair_count=repair_counts.get(task_id, 0),
            )
            for task_id, status in snapshot.task_states.items()
        ]
        return cls(
            job_id=snapshot.job_id,
            status=snapshot.status,
            ready_task_ids=snapshot.ready_task_ids,
            blocked_task_ids=snapshot.blocked_task_ids,
            tasks=tasks,
            notes=notes,
        )
