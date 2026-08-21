import pytest

from breach_models import MockModelClient
from breach_planning import (
    LocalPlanningRouter,
    PlanningRequest,
    PlanningRoute,
    PlanningValidationError,
    extract_json_object,
    golden_health_plan,
)
from breach_prompts import spec_from_objective


@pytest.mark.asyncio
async def test_local_router_validates_model_json() -> None:
    plan = golden_health_plan()
    client = MockModelClient(text=plan.model_dump_json())
    router = LocalPlanningRouter(client)
    result = await router.create_plan(
        PlanningRequest(
            job_id="job-1",
            title="Health API",
            objective="Add GET /health",
            spec=spec_from_objective("Add GET /health"),
        )
    )
    assert result.route is PlanningRoute.LOCAL
    assert result.plan.tasks[0].task_id == "scaffold"
    assert len(client.calls) == 1


@pytest.mark.asyncio
async def test_local_router_rejects_invalid_json() -> None:
    router = LocalPlanningRouter(MockModelClient(text="not a plan"))
    with pytest.raises(PlanningValidationError):
        await router.create_plan(
            PlanningRequest(
                job_id="job-1",
                title="Health API",
                objective="Add GET /health",
                spec=spec_from_objective("Add GET /health"),
            )
        )


def test_extract_json_from_fence() -> None:
    payload = extract_json_object('```json\n{"plan_version": "1"}\n```')
    assert payload["plan_version"] == "1"
