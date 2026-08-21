from __future__ import annotations

from breach_domain import ExecutionTask


class Scheduler:
    """Picks the next wave of ready tasks. Concurrency is software-owned."""

    def __init__(self, max_agent_concurrency: int) -> None:
        if max_agent_concurrency < 1:
            raise ValueError("max_agent_concurrency must be >= 1")
        self.max_agent_concurrency = max_agent_concurrency

    def select(
        self,
        ready: list[ExecutionTask],
        *,
        running_count: int = 0,
    ) -> list[ExecutionTask]:
        if running_count >= self.max_agent_concurrency:
            return []
        selected: list[ExecutionTask] = []
        for task in ready:
            if running_count + len(selected) >= self.max_agent_concurrency:
                break
            if not task.parallelizable:
                if running_count + len(selected) > 0:
                    continue
                selected.append(task)
                break
            selected.append(task)
        return selected


class RepairPolicy:
    """Caps autonomous retries. Infinite repair loops are forbidden."""

    def __init__(self, max_task_repairs: int) -> None:
        if max_task_repairs < 0:
            raise ValueError("max_task_repairs must be >= 0")
        self.max_task_repairs = max_task_repairs

    def can_repair(self, task_id: str, repair_counts: dict[str, int]) -> bool:
        return repair_counts.get(task_id, 0) < self.max_task_repairs

    def next_count(self, task_id: str, repair_counts: dict[str, int]) -> int:
        return repair_counts.get(task_id, 0) + 1
