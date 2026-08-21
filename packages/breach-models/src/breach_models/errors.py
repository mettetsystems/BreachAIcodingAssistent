from __future__ import annotations


class ModelClientError(RuntimeError):
    """Raised when a model endpoint cannot complete generate or health."""


class ModelRoleNotBoundError(LookupError):
    def __init__(self, role: str) -> None:
        self.role = role
        super().__init__(f"no model bound for role: {role}")
