from __future__ import annotations

from breach_agents import CodingAgentExecutor, GoldenPathCoder, GoldenPathReviewer
from breach_config import AppConfig
from breach_domain import ModelRole
from breach_execution import ExecutionService
from breach_models import ModelRegistry, ModelRoleNotBoundError
from breach_orchestration import (
    LocalOrchestratorAdvisor,
    MockOrchestratorAdvisor,
    Orchestrator,
    RepairPolicy,
    Scheduler,
)
from breach_storage import JobService
from breach_workspace import WorkspaceService


def build_orchestrator(
    config: AppConfig,
    jobs: JobService,
    workspaces: WorkspaceService,
    model_registry: ModelRegistry,
    execution: ExecutionService | None = None,
) -> Orchestrator:
    advisor: MockOrchestratorAdvisor | LocalOrchestratorAdvisor = MockOrchestratorAdvisor()
    try:
        advisor = LocalOrchestratorAdvisor(model_registry.client_for(ModelRole.ORCHESTRATOR))
    except ModelRoleNotBoundError:
        advisor = MockOrchestratorAdvisor()
    try:
        coder = model_registry.coding_client()
    except ModelRoleNotBoundError:
        coder = GoldenPathCoder()
    try:
        reviewer = model_registry.client_for(ModelRole.REVIEWER)
    except ModelRoleNotBoundError:
        reviewer = GoldenPathReviewer()
    executor = CodingAgentExecutor(
        jobs,
        workspaces,
        coder,
        reviewer,
        execution=execution,
        max_review_rounds=config.max_task_repairs,
    )
    return Orchestrator(
        jobs,
        workspaces,
        scheduler=Scheduler(config.max_agent_concurrency),
        policy=RepairPolicy(config.max_task_repairs),
        advisor=advisor,
        executor=executor,
    )
