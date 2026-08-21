import pytest

from breach_planning import (
    ClassifierDecision,
    HybridPlanningRouter,
    MockPlanningRouter,
    PlanningEscalationDenied,
    PlanningRequest,
    PlanningRoute,
)
from breach_prompts import spec_from_objective


class _FixedClassifier:
    def __init__(self, route: str) -> None:
        self._route = route

    async def classify(self, request: PlanningRequest) -> ClassifierDecision:
        return ClassifierDecision(route=self._route, reason="test")


def _request() -> PlanningRequest:
    return PlanningRequest(
        job_id="job-1",
        title="Health API",
        objective="Add GET /health",
        spec=spec_from_objective("Add GET /health"),
    )


@pytest.mark.asyncio
async def test_hybrid_local_route() -> None:
    router = HybridPlanningRouter(
        _FixedClassifier("local"),
        MockPlanningRouter(),
        MockPlanningRouter(),
        local_only=True,
    )
    result = await router.create_plan(_request())
    assert result.route is PlanningRoute.SWITCHYARD_LOCAL
    assert result.classifier_reason == "test"


@pytest.mark.asyncio
async def test_hybrid_denies_foundation_when_local_only() -> None:
    router = HybridPlanningRouter(
        _FixedClassifier("foundation"),
        MockPlanningRouter(),
        MockPlanningRouter(),
        local_only=True,
    )
    with pytest.raises(PlanningEscalationDenied):
        await router.create_plan(_request())


@pytest.mark.asyncio
async def test_hybrid_foundation_when_allowed() -> None:
    router = HybridPlanningRouter(
        _FixedClassifier("foundation"),
        MockPlanningRouter(),
        MockPlanningRouter(),
        local_only=False,
    )
    result = await router.create_plan(_request())
    assert result.route is PlanningRoute.SWITCHYARD_FOUNDATION
