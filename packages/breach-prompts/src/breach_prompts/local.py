from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from breach_prompts.errors import PromptNotFoundError, PromptValidationError
from breach_prompts.models import ImportedPrompt, PromptKind, PromptSummary
from breach_prompts.paths import (
    METADATA_FILENAME,
    OPTIMIZED_CANDIDATES,
    SPEC_FILENAME,
    safe_child,
)
from breach_prompts.spec import CodingPromptSpec


class LocalArtifactSource:
    """Reads PromptPiper-style folders without opening PromptPiperCode's database."""

    def __init__(self, *roots: Path, artifacts_root: Path | None = None) -> None:
        self._roots = [path.expanduser() for path in roots if path is not None]
        self._artifacts_root = artifacts_root.expanduser() if artifacts_root else None

    async def list_prompts(self) -> list[PromptSummary]:
        summaries: list[PromptSummary] = []
        seen: set[str] = set()
        for directory in self._prompt_directories():
            prompt = self._load_directory(directory)
            if prompt.prompt_id in seen:
                continue
            seen.add(prompt.prompt_id)
            summaries.append(prompt.summary())
        return summaries

    async def get_prompt(self, prompt_id: str) -> ImportedPrompt:
        for root in self._existing_roots():
            try:
                directory = safe_child(root, prompt_id)
            except PromptNotFoundError:
                continue
            if directory.is_dir() and (directory / SPEC_FILENAME).is_file():
                return self._load_directory(directory)
        for directory in self._prompt_directories():
            prompt = self._load_directory(directory)
            if prompt.prompt_id == prompt_id:
                return prompt
        raise PromptNotFoundError(prompt_id)

    def _existing_roots(self) -> list[Path]:
        return [root for root in self._roots if root.is_dir()]

    def _prompt_directories(self) -> list[Path]:
        found: list[Path] = []
        for root in self._existing_roots():
            if (root / SPEC_FILENAME).is_file():
                found.append(root)
            for child in sorted(root.iterdir()):
                if child.is_dir() and (child / SPEC_FILENAME).is_file():
                    found.append(child)
        return found

    def _load_directory(self, directory: Path) -> ImportedPrompt:
        spec_path = directory / SPEC_FILENAME
        try:
            spec = CodingPromptSpec.model_validate_json(spec_path.read_text(encoding="utf-8"))
        except (OSError, ValidationError, ValueError) as exc:
            raise PromptValidationError(f"invalid {SPEC_FILENAME} in {directory}") from exc
        metadata = _read_metadata(directory)
        prompt_id = str(metadata.get("prompt_id") or directory.name)
        title = str(metadata.get("title") or spec.objective or directory.name)
        abstract = str(metadata.get("abstract") or "")
        tags = [str(tag) for tag in metadata.get("tags") or []]
        version = metadata.get("version")
        version_int = int(version) if isinstance(version, int) else None
        optimized = _read_optimized(directory, metadata, self._artifacts_root)
        return ImportedPrompt(
            prompt_id=prompt_id,
            title=title,
            source=PromptKind.LOCAL_ARTIFACT,
            spec=spec,
            optimized_prompt=optimized,
            version=version_int,
            abstract=abstract,
            tags=tags,
        )


def _read_metadata(directory: Path) -> dict[str, Any]:
    path = directory / METADATA_FILENAME
    if not path.is_file():
        return {}
    loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, dict) else {}


def _read_optimized(
    directory: Path,
    metadata: dict[str, Any],
    artifacts_root: Path | None,
) -> str:
    for name in OPTIMIZED_CANDIDATES:
        candidate = directory / name
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8")
    artifact_paths = metadata.get("artifact_paths")
    if isinstance(artifact_paths, dict):
        relative = artifact_paths.get("optimized_md") or artifact_paths.get("canonical_md")
        if isinstance(relative, str) and relative:
            relative_path = Path(relative)
            search: list[Path] = [directory / relative_path]
            if artifacts_root is not None:
                search.append(artifacts_root / relative_path)
            for candidate in search:
                if candidate.is_file() and _is_under(candidate, directory, artifacts_root):
                    return candidate.read_text(encoding="utf-8")
    return ""


def _is_under(candidate: Path, *roots: Path | None) -> bool:
    resolved = candidate.resolve()
    for root in roots:
        if root is None:
            continue
        if resolved.is_relative_to(root.resolve()):
            return True
    return False
