from __future__ import annotations

from collections import defaultdict, deque
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from breach_domain.enums import (
    EventType,
    JobStatus,
    ModelRole,
    PlanningMode,
    RiskLevel,
    RuntimeProfile,
    TaskStatus,
)


class ExecutionTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    objective: str = Field(min_length=1)
    dependencies: list[str] = Field(default_factory=list)
    relevant_files: list[str] = Field(default_factory=list)
    expected_files: list[str] = Field(default_factory=list)
    acceptance_criteria: list[str] = Field(default_factory=list)
    suggested_tests: list[str] = Field(default_factory=list)
    risk_level: RiskLevel
    parallelizable: bool

    @field_validator("task_id")
    @classmethod
    def task_id_not_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("task_id must not be blank")
        return stripped


class ExecutionPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_version: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    assumptions: list[str] = Field(default_factory=list)
    architecture_decisions: list[str] = Field(default_factory=list)
    tasks: list[ExecutionTask] = Field(min_length=1)
    final_validation: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_task_graph(self) -> ExecutionPlan:
        ids = [task.task_id for task in self.tasks]
        unique = set(ids)
        if len(ids) != len(unique):
            raise ValueError("task_id values must be unique")

        for task in self.tasks:
            if task.task_id in task.dependencies:
                raise ValueError(f"task {task.task_id} cannot depend on itself")
            missing = [dep for dep in task.dependencies if dep not in unique]
            if missing:
                raise ValueError(
                    f"task {task.task_id} has unknown dependencies: {missing}"
                )

        if _task_graph_has_cycle(self.tasks):
            raise ValueError("task dependencies contain a cycle")
        return self


class Workspace(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    workspace_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    root: Path


class AgentAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent_id: str = Field(min_length=1)
    task_id: str = Field(min_length=1)
    job_id: str = Field(min_length=1)
    role: ModelRole
    status: TaskStatus = TaskStatus.PENDING
    token_budget: int | None = Field(default=None, ge=0)


class Job(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    status: JobStatus = JobStatus.CREATED
    created_at: datetime
    updated_at: datetime
    workspace_id: str | None = None
    paused_from: JobStatus | None = None
    prompt_id: str | None = None
    plan: ExecutionPlan | None = None
    task_states: dict[str, TaskStatus] = Field(default_factory=dict)
    repair_counts: dict[str, int] = Field(default_factory=dict)
    queued_at: datetime | None = None
    auto_run: bool = False
    session_id: str | None = None
    parent_job_id: str | None = None
    iteration: int = Field(default=1, ge=1)

    @field_validator("repair_counts")
    @classmethod
    def repair_counts_non_negative(cls, value: dict[str, int]) -> dict[str, int]:
        negative = [key for key, count in value.items() if count < 0]
        if negative:
            raise ValueError(f"repair_counts must be >= 0: {negative}")
        return value


class CodingSession(BaseModel):
    """Durable local coding session spanning one or more job iterations."""

    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1)
    title: str = Field(min_length=1)
    created_at: datetime
    updated_at: datetime
    latest_job_id: str | None = None
    iteration_count: int = Field(default=0, ge=0)
    archived: bool = False


class AuditEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1)
    event_type: EventType
    timestamp: datetime
    message: str = Field(min_length=1)
    job_id: str | None = None
    task_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class GpuDevice(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    index: int | None = Field(default=None, ge=0)
    vram_mib: int | None = Field(default=None, ge=0)


class HardwareProfile(BaseModel):
    """Portable inventory. No NVIDIA, CUDA, or Podman types."""

    model_config = ConfigDict(extra="forbid")

    architecture: str = Field(min_length=1)
    cpu_model: str = Field(min_length=1)
    cpu_cores: int = Field(ge=1)
    ram_bytes: int = Field(ge=0)
    disk_free_bytes: int = Field(ge=0)
    gpus: list[GpuDevice] = Field(default_factory=list)
    driver: str | None = None
    container_engine: str | None = None


class NetworkPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    planning_network: str = "optional"
    coding_network: str = "disabled"
    testing_network: str = "disabled"
    dependency_download: bool = False


class RuntimeConfiguration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    profile: RuntimeProfile
    local_only: bool
    planning_mode: PlanningMode
    max_agent_concurrency: int = Field(ge=1)
    max_task_repairs: int = Field(ge=0)
    network: NetworkPolicy = Field(default_factory=NetworkPolicy)


def _task_graph_has_cycle(tasks: list[ExecutionTask]) -> bool:
    incoming: dict[str, int] = {task.task_id: 0 for task in tasks}
    outgoing: dict[str, list[str]] = defaultdict(list)
    for task in tasks:
        for dependency in task.dependencies:
            outgoing[dependency].append(task.task_id)
            incoming[task.task_id] += 1

    ready = deque(task_id for task_id, count in incoming.items() if count == 0)
    seen = 0
    while ready:
        current = ready.popleft()
        seen += 1
        for nxt in outgoing[current]:
            incoming[nxt] -= 1
            if incoming[nxt] == 0:
                ready.append(nxt)
    return seen != len(tasks)
