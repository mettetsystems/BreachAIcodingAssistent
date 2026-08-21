from __future__ import annotations

from breach_planning.golden import golden_health_plan
from breach_planning.schemas import PlanningRequest, PlanningResult, PlanningRoute


class MockPlanningRouter:
    """CPU mock. Returns the golden-path ExecutionPlan with no model calls."""

    async def create_plan(self, request: PlanningRequest) -> PlanningResult:
        return PlanningResult(
            plan=golden_health_plan(title=request.title),
            route=PlanningRoute.MOCK,
        )
