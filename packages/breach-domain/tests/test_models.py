from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

from breach_domain import (
    AgentAssignment,
    AuditEvent,
    EventType,
    ExecutionPlan,
    ExecutionTask,
    Job,
    JobStatus,
    ModelRole,
    RiskLevel,
    RuntimeConfiguration,
    RuntimeProfile,
    TaskStatus,
    Workspace,
)


def _task(
    task_id: str,
    *,
    dependencies: list[str] | None = None,
    parallelizable: bool = True,
) -> ExecutionTask:
    return ExecutionTask(
        task_id=task_id,
        title=f"Task {task_id}",
        objective=f"Do {task_id}",
        dependencies=dependencies or [],
        relevant_files=[],
        expected_files=["README.md"],
        acceptance_criteria=["works"],
        suggested_tests=["pytest"],
        risk_level=RiskLevel.LOW,
        parallelizable=parallelizable,
    )


def test_execution_plan_accepts_valid_graph() -> None:
    plan = ExecutionPlan(
        plan_version="1",
        summary="Create a health API",
        assumptions=["local only"],
        architecture_decisions=["FastAPI"],
        tasks=[_task("scaffold"), _task("tests", dependencies=["scaffold"])],
        final_validation=["pytest passes"],
    )
    assert len(plan.tasks) == 2


def test_execution_plan_rejects_unknown_dependency() -> None:
    with pytest.raises(ValidationError, match="unknown dependencies"):
        ExecutionPlan(
            plan_version="1",
            summary="broken",
            tasks=[_task("a", dependencies=["missing"])],
            final_validation=[],
        )


def test_execution_plan_rejects_duplicate_task_ids() -> None:
    with pytest.raises(ValidationError, match="unique"):
        ExecutionPlan(
            plan_version="1",
            summary="dupes",
            tasks=[_task("a"), _task("a")],
            final_validation=[],
        )


def test_execution_plan_rejects_cycle() -> None:
    with pytest.raises(ValidationError, match="cycle"):
        ExecutionPlan(
            plan_version="1",
            summary="cycle",
            tasks=[
                _task("a", dependencies=["b"]),
                _task("b", dependencies=["a"]),
            ],
            final_validation=[],
        )


def test_execution_plan_rejects_self_dependency() -> None:
    with pytest.raises(ValidationError, match="itself"):
        ExecutionPlan(
            plan_version="1",
            summary="self",
            tasks=[_task("a", dependencies=["a"])],
            final_validation=[],
        )


def test_execution_plan_rejects_extra_fields() -> None:
    with pytest.raises(ValidationError):
        ExecutionPlan.model_validate(
            {
                "plan_version": "1",
                "summary": "extra",
                "tasks": [_task("a").model_dump()],
                "final_validation": [],
                "secret_chain_of_thought": "nope",
            }
        )


def test_job_defaults_to_created() -> None:
    now = datetime.now(UTC)
    job = Job(job_id="job-1", title="Health API", created_at=now, updated_at=now)
    assert job.status is JobStatus.CREATED
    assert job.plan is None
    assert job.paused_from is None
    assert job.prompt_id is None


def test_workspace_uses_path_object(tmp_path: Path) -> None:
    workspace = Workspace(
        workspace_id="ws-1",
        job_id="job-1",
        root=tmp_path / "jobs" / "job-1",
    )
    assert workspace.root == tmp_path / "jobs" / "job-1"


def test_agent_assignment_and_audit_event() -> None:
    now = datetime.now(UTC)
    assignment = AgentAssignment(
        agent_id="agent-1",
        task_id="a",
        job_id="job-1",
        role=ModelRole.CODER,
        status=TaskStatus.RUNNING,
        token_budget=8000,
    )
    event = AuditEvent(
        event_id="evt-1",
        event_type=EventType.TASK_STARTED,
        timestamp=now,
        message="coder started",
        job_id="job-1",
        task_id="a",
    )
    assert assignment.role is ModelRole.CODER
    assert event.event_type is EventType.TASK_STARTED


def test_hardware_profile_is_portable() -> None:
    from breach_domain import GpuDevice, HardwareProfile

    profile = HardwareProfile(
        architecture="x86_64",
        cpu_model="test-cpu",
        cpu_cores=8,
        ram_bytes=16,
        disk_free_bytes=32,
        gpus=[GpuDevice(name="mock-gpu", index=0, vram_mib=8192)],
        driver="575.00",
        container_engine="podman",
    )
    assert profile.gpus[0].name == "mock-gpu"
    with pytest.raises(ValidationError):
        HardwareProfile(
            architecture="x86_64",
            cpu_model="bad",
            cpu_cores=0,
            ram_bytes=0,
            disk_free_bytes=0,
        )


def test_runtime_configuration_enforces_limits() -> None:
    with pytest.raises(ValidationError):
        RuntimeConfiguration(
            profile=RuntimeProfile.CPU,
            local_only=True,
            planning_mode="LOCAL",  # type: ignore[arg-type]
            max_agent_concurrency=0,
            max_task_repairs=3,
        )
