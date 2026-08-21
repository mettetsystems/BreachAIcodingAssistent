from __future__ import annotations


class PromptSourceError(RuntimeError):
    """Raised when a prompt source cannot complete a request."""


class PromptNotFoundError(LookupError):
    def __init__(self, prompt_id: str) -> None:
        self.prompt_id = prompt_id
        super().__init__(f"prompt not found: {prompt_id}")


class PromptValidationError(ValueError):
    """Raised when coding_prompt_spec.json cannot be ingested."""
