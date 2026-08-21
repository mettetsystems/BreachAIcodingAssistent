from __future__ import annotations

from typing import Any

import httpx
from pydantic import ValidationError

from breach_prompts import (
    ImportedPrompt,
    PromptKind,
    PromptNotFoundError,
    PromptSourceError,
    PromptSummary,
    PromptValidationError,
)
from breach_prompts.spec import CodingPromptSpec

SPEC_ARTIFACT = "coding_prompt_spec.json"
OPTIMIZED_ARTIFACTS = ("optimized_prompt.md", "optimized_prompt.txt", "canonical_prompt.md")


class PromptPiperSource:
    """HTTP PromptSource for PromptPiperCode. No shared database."""

    def __init__(
        self,
        base_url: str,
        client: httpx.AsyncClient | None = None,
        *,
        timeout: float = 5.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._owns_client = client is None
        self._client = client or httpx.AsyncClient(timeout=timeout)

    async def aclose(self) -> None:
        if self._owns_client:
            await self._client.aclose()

    async def list_prompts(self) -> list[PromptSummary]:
        payload = await self._get_json("/registry/prompts")
        if not isinstance(payload, list):
            raise PromptSourceError("PromptPiper list_prompts returned a non-list")
        return [_summary_from_registry(item) for item in payload]

    async def get_prompt(self, prompt_id: str) -> ImportedPrompt:
        detail = await self._get_json(f"/registry/prompts/{prompt_id}", not_found=prompt_id)
        spec_text = await self._get_text(
            f"/registry/prompts/{prompt_id}/artifacts/{SPEC_ARTIFACT}",
            not_found=prompt_id,
        )
        try:
            spec = CodingPromptSpec.model_validate_json(spec_text)
        except (ValidationError, ValueError) as exc:
            raise PromptValidationError(f"invalid {SPEC_ARTIFACT} for {prompt_id}") from exc
        optimized = await self._optimized_prompt(prompt_id, detail)
        metadata = detail.get("metadata") if isinstance(detail, dict) else {}
        if not isinstance(metadata, dict):
            metadata = {}
        title = str(metadata.get("title") or spec.objective or prompt_id)
        abstract = str(metadata.get("abstract") or "")
        tags = [str(tag) for tag in metadata.get("tags") or []]
        version = metadata.get("version")
        version_int = int(version) if isinstance(version, int) else None
        return ImportedPrompt(
            prompt_id=prompt_id,
            title=title,
            source=PromptKind.PROMPTPIPER,
            spec=spec,
            optimized_prompt=optimized,
            version=version_int,
            abstract=abstract,
            tags=tags,
        )

    async def _optimized_prompt(self, prompt_id: str, detail: Any) -> str:
        for filename in OPTIMIZED_ARTIFACTS:
            try:
                return await self._get_text(
                    f"/registry/prompts/{prompt_id}/artifacts/{filename}",
                    not_found=prompt_id,
                )
            except PromptNotFoundError:
                continue
        canonical = detail.get("canonical_prompt") if isinstance(detail, dict) else None
        if isinstance(canonical, str):
            return canonical
        return ""

    async def _get_json(self, path: str, *, not_found: str | None = None) -> Any:
        response = await self._request("GET", path, not_found=not_found)
        try:
            return response.json()
        except ValueError as exc:
            raise PromptSourceError(f"PromptPiper returned invalid JSON for {path}") from exc

    async def _get_text(self, path: str, *, not_found: str | None = None) -> str:
        response = await self._request("GET", path, not_found=not_found)
        return response.text

    async def _request(
        self, method: str, path: str, *, not_found: str | None = None
    ) -> httpx.Response:
        url = f"{self._base_url}{path}"
        try:
            response = await self._client.request(method, url)
        except httpx.HTTPError as exc:
            raise PromptSourceError(f"PromptPiper request failed: {url}") from exc
        if response.status_code == 404:
            raise PromptNotFoundError(not_found or path)
        if response.is_error:
            raise PromptSourceError(
                f"PromptPiper {path} returned HTTP {response.status_code}"
            )
        return response


def _summary_from_registry(item: Any) -> PromptSummary:
    if not isinstance(item, dict):
        raise PromptSourceError("PromptPiper prompt summary was not an object")
    prompt_id = str(item.get("prompt_id") or "")
    title = str(item.get("title") or prompt_id)
    if not prompt_id or not title:
        raise PromptSourceError("PromptPiper prompt summary missing prompt_id or title")
    version = item.get("version")
    return PromptSummary(
        prompt_id=prompt_id,
        title=title,
        source=PromptKind.PROMPTPIPER,
        version=int(version) if isinstance(version, int) else None,
        abstract=str(item.get("abstract") or ""),
        tags=[str(tag) for tag in item.get("tags") or []],
    )
