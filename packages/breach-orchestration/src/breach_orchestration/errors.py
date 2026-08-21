from __future__ import annotations


class OrchestrationError(RuntimeError):
    """Raised when orchestration cannot start or continue."""


class OrchestrationNotReadyError(OrchestrationError):
    def __init__(self, job_id: str, status: str) -> None:
        self.job_id = job_id
        self.status = status
        super().__init__(f"job {job_id} is not ready to orchestrate (status={status})")


class PlanMissingError(OrchestrationError):
    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"job {job_id} has no execution plan")
