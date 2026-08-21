from __future__ import annotations

from breach_planning.errors import PlanningEscalationDenied
from breach_planning.protocol import PlanningClassifier, PlanningRouter
from breach_planning.schemas import PlanningRequest, PlanningResult, PlanningRoute


class HybridPlanningRouter:
    """Switchyard classifier chooses local vs foundation. Never silently escalates."""

    def __init__(
        self,
        classifier: PlanningClassifier,
        local: PlanningRouter,
        foundation: PlanningRouter,
        *,
        local_only: bool,
    ) -> None:
        self._classifier = classifier
        self._local = local
        self._foundation = foundation
        self._local_only = local_only

    async def create_plan(self, request: PlanningRequest) -> PlanningResult:
        decision = await self._classifier.classify(request)
        if decision.route == "foundation":
            if self._local_only:
                raise PlanningEscalationDenied(
                    "classifier chose foundation planning while local_only is true"
                )
            result = await self._foundation.create_plan(request)
            return result.model_copy(
                update={
                    "route": PlanningRoute.SWITCHYARD_FOUNDATION,
                    "classifier_reason": decision.reason or result.classifier_reason,
                }
            )
        result = await self._local.create_plan(request)
        return result.model_copy(
            update={
                "route": PlanningRoute.SWITCHYARD_LOCAL,
                "classifier_reason": decision.reason or result.classifier_reason,
            }
        )
