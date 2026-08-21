from __future__ import annotations

from typing import Protocol

from breach_planning.schemas import ClassifierDecision, PlanningRequest, PlanningResult


class PlanningRouter(Protocol):
    async def create_plan(self, request: PlanningRequest) -> PlanningResult: ...


class PlanningClassifier(Protocol):
    async def classify(self, request: PlanningRequest) -> ClassifierDecision: ...
