from breach_domain import ExecutionTask, RiskLevel
from breach_orchestration import RepairPolicy, Scheduler


def _task(
    task_id: str, *, parallelizable: bool, dependencies: list[str] | None = None
) -> ExecutionTask:
    return ExecutionTask(
        task_id=task_id,
        title=task_id,
        objective=task_id,
        dependencies=dependencies or [],
        risk_level=RiskLevel.LOW,
        parallelizable=parallelizable,
    )


def test_scheduler_serializes_non_parallelizable() -> None:
    scheduler = Scheduler(max_agent_concurrency=2)
    selected = scheduler.select(
        [_task("scaffold", parallelizable=False), _task("other", parallelizable=True)]
    )
    assert [task.task_id for task in selected] == ["scaffold"]


def test_scheduler_fills_parallel_slots() -> None:
    scheduler = Scheduler(max_agent_concurrency=2)
    selected = scheduler.select(
        [_task("tests", parallelizable=True), _task("docs", parallelizable=True)]
    )
    assert [task.task_id for task in selected] == ["tests", "docs"]


def test_repair_policy_caps_retries() -> None:
    policy = RepairPolicy(max_task_repairs=3)
    counts = {"tests": 2}
    assert policy.can_repair("tests", counts) is True
    counts["tests"] = policy.next_count("tests", counts)
    assert counts["tests"] == 3
    assert policy.can_repair("tests", counts) is False
