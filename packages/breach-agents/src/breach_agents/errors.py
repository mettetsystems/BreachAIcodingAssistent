from __future__ import annotations


class AgentError(RuntimeError):
    """Raised when a coding session cannot complete a tool or parse a response."""
