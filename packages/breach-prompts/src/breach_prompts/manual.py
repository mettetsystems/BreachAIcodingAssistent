from __future__ import annotations

from uuid import uuid4

from breach_prompts.errors import PromptNotFoundError
from breach_prompts.models import ImportedPrompt, PromptKind, PromptSummary
from breach_prompts.spec import CodingPromptSpec, spec_from_objective


def new_manual_prompt_id() -> str:
    return f"manual-{uuid4().hex[:8]}"


class ManualPromptSource:
    """In-memory prompt source used for operator paste and tests."""

    def __init__(self) -> None:
        self._prompts: dict[str, ImportedPrompt] = {}

    async def save(self, prompt: ImportedPrompt) -> None:
        self._prompts[prompt.prompt_id] = prompt.model_copy(deep=True)

    async def get(self, prompt_id: str) -> ImportedPrompt | None:
        prompt = self._prompts.get(prompt_id)
        return prompt.model_copy(deep=True) if prompt is not None else None

    async def list_summaries(self) -> list[PromptSummary]:
        return [prompt.summary() for prompt in self._prompts.values()]

    async def list_prompts(self) -> list[PromptSummary]:
        return await self.list_summaries()

    async def get_prompt(self, prompt_id: str) -> ImportedPrompt:
        prompt = await self.get(prompt_id)
        if prompt is None:
            raise PromptNotFoundError(prompt_id)
        return prompt

    async def add(
        self,
        title: str,
        *,
        optimized_prompt: str,
        spec: CodingPromptSpec | None = None,
        prompt_id: str | None = None,
        abstract: str = "",
        tags: list[str] | None = None,
    ) -> ImportedPrompt:
        resolved_id = prompt_id or new_manual_prompt_id()
        prompt = ImportedPrompt(
            prompt_id=resolved_id,
            title=title,
            source=PromptKind.MANUAL,
            spec=spec or spec_from_objective(title),
            optimized_prompt=optimized_prompt,
            abstract=abstract,
            tags=list(tags or []),
        )
        await self.save(prompt)
        return prompt
