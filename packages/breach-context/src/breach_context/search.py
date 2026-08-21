from __future__ import annotations

from pathlib import Path

from breach_context.mapper import RepoMapper
from breach_context.models import RepoEntryKind, SearchHit

_TEXT_SUFFIXES = frozenset(
    {
        "",
        ".py",
        ".md",
        ".txt",
        ".toml",
        ".json",
        ".yaml",
        ".yml",
        ".ini",
        ".cfg",
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".css",
        ".html",
        ".rst",
    }
)


class FilesystemTextSearcher:
    """Literal substring search over project files. No ripgrep binary required."""

    def __init__(self, mapper: RepoMapper | None = None) -> None:
        self._mapper = mapper or RepoMapper()

    def search(self, project_root: Path, pattern: str, *, limit: int = 50) -> list[SearchHit]:
        if not pattern:
            return []
        hits: list[SearchHit] = []
        for entry in self._mapper.map(project_root):
            if entry.kind is not RepoEntryKind.FILE:
                continue
            if entry.suffix not in _TEXT_SUFFIXES:
                continue
            path = project_root / entry.path
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for index, line in enumerate(text.splitlines(), start=1):
                if pattern in line:
                    hits.append(SearchHit(path=entry.path, line=index, text=line.strip()))
                    if len(hits) >= limit:
                        return hits
        return hits
