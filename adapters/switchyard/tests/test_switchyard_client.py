import httpx
import pytest

from breach_domain import ComponentStatus
from breach_planning import (
    PlanningRequest,
    PlanningRoute,
    golden_health_plan,
)
from breach_prompts import spec_from_objective
from breach_switchyard import SwitchyardClient


def _handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == "/health":
        return httpx.Response(200, json={"status": "ok"})
    if path == "/v1/classify":
        return httpx.Response(200, json={"route": "foundation", "reason": "complex"})
    if path == "/v1/plan":
        return httpx.Response(200, json={"plan": golden_health_plan().model_dump(mode="json")})
    return httpx.Response(404)


def _request() -> PlanningRequest:
    return PlanningRequest(
        job_id="job-1",
        title="Health API",
        objective="Add GET /health",
        spec=spec_from_objective("Add GET /health"),
    )


@pytest.mark.asyncio
async def test_switchyard_classify_plan_and_health() -> None:
    async with httpx.AsyncClient(transport=httpx.MockTransport(_handler), timeout=1.0) as client:
        switchyard = SwitchyardClient("http://switchyard.test", client=client)
        assert await switchyard.health() is ComponentStatus.OK
        decision = await switchyard.classify(_request())
        assert decision.route == "foundation"
        result = await switchyard.create_plan(_request())
        assert result.route is PlanningRoute.SWITCHYARD_FOUNDATION
        assert result.plan.tasks[0].task_id == "scaffold"
