from __future__ import annotations

from typing import Protocol

from breach_prompts.models import ImportedPrompt, PromptSummary


class PromptSource(Protocol):
    async def list_prompts(self) -> list[PromptSummary]: ...

    async def get_prompt(self, prompt_id: str) -> ImportedPrompt: ...


class PromptRepository(Protocol):
    async def save(self, prompt: ImportedPrompt) -> None: ...

    async def get(self, prompt_id: str) -> ImportedPrompt | None: ...

    async def list_summaries(self) -> list[PromptSummary]: ...
