from __future__ import annotations

from breach_config import AppConfig
from breach_domain import ModelRole, PlanningMode
from breach_models import ModelRegistry, ModelRoleNotBoundError
from breach_planning import (
    HybridPlanningRouter,
    LocalPlanningRouter,
    MockPlanningRouter,
    PlanningRouter,
)
from breach_switchyard import SwitchyardClient


def build_planning_router(
    config: AppConfig,
    registry: ModelRegistry,
) -> tuple[PlanningRouter, SwitchyardClient | None]:
    """LOCAL uses planner or mock. HYBRID requires Switchyard URL; never silent cloud."""
    mock = MockPlanningRouter()
    try:
        local: PlanningRouter = LocalPlanningRouter(registry.client_for(ModelRole.PLANNER))
    except ModelRoleNotBoundError:
        local = mock
    if config.planning_mode is PlanningMode.LOCAL or not config.switchyard_base_url:
        return local, None
    switchyard = SwitchyardClient(config.switchyard_base_url)
    hybrid: PlanningRouter = HybridPlanningRouter(
        classifier=switchyard,
        local=local,
        foundation=switchyard,
        local_only=config.local_only,
    )
    return hybrid, switchyard
