from __future__ import annotations

from breach_domain import ExecutionPlan, ExecutionTask, TaskStatus

ACTIVE = frozenset({TaskStatus.PENDING, TaskStatus.READY, TaskStatus.REPAIRING})
FINISHED = frozenset({TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED})


class TaskGraph:
    """Read-only view of an ExecutionPlan DAG. Does not mutate job state."""

    def __init__(self, plan: ExecutionPlan) -> None:
        self.plan = plan
        self._by_id = {task.task_id: task for task in plan.tasks}

    def task(self, task_id: str) -> ExecutionTask:
        return self._by_id[task_id]

    def status_of(self, task_id: str, states: dict[str, TaskStatus]) -> TaskStatus:
        return states.get(task_id, TaskStatus.PENDING)

    def dependencies_met(self, task: ExecutionTask, states: dict[str, TaskStatus]) -> bool:
        return all(self.status_of(dep, states) is TaskStatus.COMPLETED for dep in task.dependencies)

    def ready(self, states: dict[str, TaskStatus]) -> list[ExecutionTask]:
        ready: list[ExecutionTask] = []
        for task in self.plan.tasks:
            status = self.status_of(task.task_id, states)
            if status not in ACTIVE:
                continue
            if self.dependencies_met(task, states):
                ready.append(task)
        return ready

    def blocked(self, states: dict[str, TaskStatus]) -> list[ExecutionTask]:
        blocked: list[ExecutionTask] = []
        for task in self.plan.tasks:
            status = self.status_of(task.task_id, states)
            if status in FINISHED or status is TaskStatus.RUNNING:
                continue
            if not self.dependencies_met(task, states):
                blocked.append(task)
        return blocked

    def all_completed(self, states: dict[str, TaskStatus]) -> bool:
        return all(
            self.status_of(task.task_id, states) is TaskStatus.COMPLETED for task in self.plan.tasks
        )

    def has_failed(self, states: dict[str, TaskStatus]) -> bool:
        return any(
            self.status_of(task.task_id, states) is TaskStatus.FAILED for task in self.plan.tasks
        )

    def initial_states(self) -> dict[str, TaskStatus]:
        return {task.task_id: TaskStatus.PENDING for task in self.plan.tasks}
