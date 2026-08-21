from __future__ import annotations

from typing import Any

import httpx
from pydantic import ValidationError

from breach_domain import ComponentStatus, ExecutionPlan
from breach_planning import (
    ClassifierDecision,
    PlanningError,
    PlanningRequest,
    PlanningResult,
    PlanningRoute,
    PlanningValidationError,
)


class SwitchyardClient:
    """HTTP client for the Switchyard planning adapter contract."""

    def __init__(
        self,
        base_url: str,
        client: httpx.AsyncClient | None = None,
        *,
        timeout: float = 2.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def health(self) -> ComponentStatus:
        try:
            response = await self._request("GET", "/health")
        except PlanningError:
            return ComponentStatus.UNREACHABLE
        if response.status_code == 200:
            return ComponentStatus.OK
        return ComponentStatus.UNREACHABLE

    async def classify(self, request: PlanningRequest) -> ClassifierDecision:
        body = await self._post_json("/v1/classify", _request_payload(request))
        route = body.get("route") if isinstance(body, dict) else None
        if route == "local" or route == "foundation":
            reason = body.get("reason") if isinstance(body, dict) else ""
            return ClassifierDecision(
                route=route,
                reason=str(reason) if reason is not None else "",
            )
        raise PlanningError("Switchyard classifier returned an unknown route")

    async def create_plan(self, request: PlanningRequest) -> PlanningResult:
        body = await self._post_json("/v1/plan", _request_payload(request))
        if not isinstance(body, dict) or "plan" not in body:
            raise PlanningError("Switchyard plan response missing plan")
        try:
            plan = ExecutionPlan.model_validate(body["plan"])
        except ValidationError as exc:
            raise PlanningValidationError("Switchyard plan was not a valid ExecutionPlan") from exc
        return PlanningResult(plan=plan, route=PlanningRoute.SWITCHYARD_FOUNDATION)

    async def _post_json(self, path: str, payload: dict[str, Any]) -> Any:
        response = await self._request("POST", path, json=payload)
        if response.is_error:
            raise PlanningError(f"Switchyard {path} returned HTTP {response.status_code}")
        try:
            return response.json()
        except ValueError as exc:
            raise PlanningError(f"Switchyard {path} returned invalid JSON") from exc

    async def _request(
        self,
        method: str,
        path: str,
        json: dict[str, Any] | None = None,
    ) -> httpx.Response:
        url = f"{self._base_url}{path}"
        try:
            return await self._client.request(method, url, json=json)
        except httpx.HTTPError as exc:
            raise PlanningError(f"Switchyard request failed: {url}") from exc


def _request_payload(request: PlanningRequest) -> dict[str, Any]:
    return {
        "job_id": request.job_id,
        "title": request.title,
        "objective": request.objective,
        "spec": request.spec.model_dump(mode="json"),
        "optimized_prompt": request.optimized_prompt,
    }
