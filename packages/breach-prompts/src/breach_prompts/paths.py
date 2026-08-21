from __future__ import annotations

from pathlib import Path

from breach_prompts.errors import PromptNotFoundError

SPEC_FILENAME = "coding_prompt_spec.json"
METADATA_FILENAME = "metadata.yaml"
OPTIMIZED_CANDIDATES = ("optimized_prompt.md", "optimized_prompt.txt", "canonical_prompt.md")


def safe_child(root: Path, name: str) -> Path:
    """Resolve `root / name` without leaving `root`."""
    if Path(name).name != name or name in {".", ".."}:
        raise PromptNotFoundError(name)
    resolved_root = root.resolve()
    candidate = (resolved_root / name).resolve()
    if not candidate.is_relative_to(resolved_root):
        raise PromptNotFoundError(name)
    return candidate
