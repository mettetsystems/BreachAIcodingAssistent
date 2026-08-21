from __future__ import annotations


class ExecutionError(RuntimeError):
    """Raised when an execution tool cannot complete."""


class CommandDeniedError(ExecutionError):
    """Command blocked by allowlist or network policy."""


class CommandTimeoutError(ExecutionError):
    """Command exceeded its timeout."""


class PatchError(ExecutionError):
    """Unified diff could not be applied inside the project."""
