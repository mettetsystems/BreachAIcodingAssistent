from __future__ import annotations

import json
from typing import Any

from pydantic import ValidationError

from breach_domain import ExecutionPlan
from breach_models import ChatMessage, ModelClient, ModelClientError, ModelRequest
from breach_planning.errors import PlanningError, PlanningValidationError
from breach_planning.schemas import PlanningRequest, PlanningResult, PlanningRoute

_SYSTEM = (
    "You are the BreachSDE local planner. Reply with a single JSON object that validates "
    "as ExecutionPlan. Keys: plan_version, summary, assumptions, architecture_decisions, "
    "tasks, final_validation. Each task needs task_id, title, objective, dependencies, "
    "relevant_files, expected_files, acceptance_criteria, suggested_tests, risk_level "
    "(low|medium|high), parallelizable. Unique task_id values, no cycles, no extra keys. "
    "Do not include chain-of-thought."
)


class LocalPlanningRouter:
    """Asks the PLANNER ModelClient for JSON and validates ExecutionPlan."""

    def __init__(self, client: ModelClient) -> None:
        self._client = client

    async def create_plan(self, request: PlanningRequest) -> PlanningResult:
        prompt = (
            f"Job: {request.title}\n"
            f"Objective: {request.objective}\n"
            f"Spec JSON:\n{request.spec.model_dump_json()}\n"
        )
        if request.optimized_prompt.strip():
            prompt += f"\nOptimized prompt:\n{request.optimized_prompt.strip()}\n"
        try:
            response = await self._client.generate(
                ModelRequest(
                    messages=[
                        ChatMessage(role="system", content=_SYSTEM),
                        ChatMessage(role="user", content=prompt),
                    ]
                )
            )
        except ModelClientError as exc:
            raise PlanningError("local planner model request failed") from exc
        try:
            payload = extract_json_object(response.text)
            plan = ExecutionPlan.model_validate(payload)
        except (ValueError, ValidationError, json.JSONDecodeError) as exc:
            raise PlanningValidationError("planner output was not a valid ExecutionPlan") from exc
        return PlanningResult(plan=plan, route=PlanningRoute.LOCAL)


def extract_json_object(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("\n", 1)[-1]
        fence = stripped.rfind("```")
        if fence >= 0:
            stripped = stripped[:fence]
    start = stripped.find("{")
    end = stripped.rfind("}")
    if start < 0 or end <= start:
        raise PlanningValidationError("planner output contained no JSON object")
    loaded = json.loads(stripped[start : end + 1])
    if not isinstance(loaded, dict):
        raise PlanningValidationError("planner JSON was not an object")
    return loaded

