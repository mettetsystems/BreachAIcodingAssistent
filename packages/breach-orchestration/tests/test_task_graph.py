from breach_domain import ExecutionPlan, ExecutionTask, RiskLevel, TaskStatus
from breach_orchestration import TaskGraph


def _plan() -> ExecutionPlan:
    return ExecutionPlan(
        plan_version="1",
        summary="Health API",
        tasks=[
            ExecutionTask(
                task_id="scaffold",
                title="Scaffold",
                objective="app",
                risk_level=RiskLevel.LOW,
                parallelizable=False,
            ),
            ExecutionTask(
                task_id="tests",
                title="Tests",
                objective="pytest",
                dependencies=["scaffold"],
                risk_level=RiskLevel.LOW,
                parallelizable=True,
            ),
            ExecutionTask(
                task_id="docs",
                title="Docs",
                objective="readme",
                dependencies=["scaffold"],
                risk_level=RiskLevel.LOW,
                parallelizable=True,
            ),
        ],
    )


def test_ready_set_follows_dependencies() -> None:
    graph = TaskGraph(_plan())
    states = graph.initial_states()
    assert [task.task_id for task in graph.ready(states)] == ["scaffold"]
    assert [task.task_id for task in graph.blocked(states)] == ["tests", "docs"]
    states["scaffold"] = TaskStatus.COMPLETED
    assert [task.task_id for task in graph.ready(states)] == ["tests", "docs"]
    assert graph.blocked(states) == []
    states["tests"] = TaskStatus.COMPLETED
    states["docs"] = TaskStatus.COMPLETED
    assert graph.all_completed(states) is True
