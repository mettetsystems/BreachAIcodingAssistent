from __future__ import annotations


class PlanningError(RuntimeError):
    """Raised when planning cannot produce a validated ExecutionPlan."""


class PlanningValidationError(PlanningError):
    """Planner output was not a valid ExecutionPlan."""


class PlanningEscalationDenied(PlanningError):
    """Classifier chose foundation while local_only is set."""


class PlanningNotReadyError(ValueError):
    def __init__(self, job_id: str, status: str) -> None:
        self.job_id = job_id
        self.status = status
        super().__init__(f"job {job_id} is {status}, not ready to plan")


class PromptMissingError(LookupError):
    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"job {job_id} has no imported prompt")

