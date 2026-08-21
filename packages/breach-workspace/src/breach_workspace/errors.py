from __future__ import annotations


class PathEscapeError(ValueError):
    """Raised when a path would leave the workspace."""


class WorkspaceNotReadyError(ValueError):
    def __init__(self, job_id: str, status: str) -> None:
        self.job_id = job_id
        self.status = status
        super().__init__(f"job {job_id} is {status}, not ready for a workspace")


class WorkspaceMissingError(LookupError):
    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"job {job_id} has no workspace")


class FileToolError(ValueError):
    """Raised when a workspace file tool cannot complete."""
