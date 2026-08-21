import pytest

from breach_planning import MockPlanningRouter, PlanningRequest, PlanningRoute, golden_health_plan
from breach_prompts import spec_from_objective


@pytest.mark.asyncio
async def test_mock_router_returns_validated_golden_plan() -> None:
    router = MockPlanningRouter()
    result = await router.create_plan(
        PlanningRequest(
            job_id="job-1",
            title="Health API",
            objective="Add GET /health",
            spec=spec_from_objective("Add GET /health"),
        )
    )
    assert result.route is PlanningRoute.MOCK
    assert result.plan.tasks[0].task_id == "scaffold"
    assert result.plan.tasks[1].dependencies == ["scaffold"]
    expected = golden_health_plan(title="Health API")
    assert result.plan.summary == expected.summary
