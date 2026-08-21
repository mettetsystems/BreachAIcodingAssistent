from __future__ import annotations

from collections.abc import Sequence

from breach_prompts.errors import PromptNotFoundError, PromptSourceError
from breach_prompts.models import ImportedPrompt, PromptSummary
from breach_prompts.protocol import PromptRepository, PromptSource


class CompositePromptSource:
    """Lists unique prompts from several sources. First match wins on get."""

    def __init__(self, sources: Sequence[PromptSource]) -> None:
        self._sources = list(sources)

    async def list_prompts(self) -> list[PromptSummary]:
        summaries: list[PromptSummary] = []
        seen: set[str] = set()
        for source in self._sources:
            for item in await source.list_prompts():
                if item.prompt_id in seen:
                    continue
                seen.add(item.prompt_id)
                summaries.append(item)
        return summaries

    async def get_prompt(self, prompt_id: str) -> ImportedPrompt:
        last_error: Exception | None = None
        for source in self._sources:
            try:
                return await source.get_prompt(prompt_id)
            except PromptNotFoundError:
                continue
            except PromptSourceError as exc:
                last_error = exc
                continue
        if last_error is not None:
            raise last_error
        raise PromptNotFoundError(prompt_id)

    async def aclose(self) -> None:
        for source in self._sources:
            closer = getattr(source, "aclose", None)
            if callable(closer):
                await closer()


class RepositoryPromptSource:
    """Exposes persisted prompts (including manual imports) as a PromptSource."""

    def __init__(self, store: PromptRepository) -> None:
        self._store = store

    async def list_prompts(self) -> list[PromptSummary]:
        return await self._store.list_summaries()

    async def get_prompt(self, prompt_id: str) -> ImportedPrompt:
        prompt = await self._store.get(prompt_id)
        if prompt is None:
            raise PromptNotFoundError(prompt_id)
        return prompt
