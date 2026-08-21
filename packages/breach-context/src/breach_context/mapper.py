from __future__ import annotations

import re
from pathlib import Path

from breach_context.models import IGNORE_DIR_NAMES, RepoEntryKind, RepoMapEntry, SymbolHit

_PY_SYMBOL = re.compile(
    r"^(?P<indent>\s*)(?P<kind>async def|def|class)\s+(?P<name>[A-Za-z_][A-Za-z0-9_]*)"
)


class RepoMapper:
    """Walk a project tree. No vector DB, ripgrep, or Tree-sitter."""

    def map(self, project_root: Path) -> list[RepoMapEntry]:
        root = project_root.resolve()
        entries: list[RepoMapEntry] = []
        if not root.is_dir():
            return entries
        for path in sorted(root.rglob("*")):
            if any(part in IGNORE_DIR_NAMES for part in path.relative_to(root).parts):
                continue
            relative = path.relative_to(root).as_posix()
            if path.is_dir():
                entries.append(
                    RepoMapEntry(path=relative, kind=RepoEntryKind.DIRECTORY, suffix="", size=0)
                )
            elif path.is_file():
                entries.append(
                    RepoMapEntry(
                        path=relative,
                        kind=RepoEntryKind.FILE,
                        suffix=path.suffix,
                        size=path.stat().st_size,
                    )
                )
        return entries

    def python_symbols(self, project_root: Path) -> list[SymbolHit]:
        hits: list[SymbolHit] = []
        for entry in self.map(project_root):
            if entry.kind is not RepoEntryKind.FILE or entry.suffix != ".py":
                continue
            path = project_root / entry.path
            try:
                text = path.read_text(encoding="utf-8")
            except OSError:
                continue
            for index, line in enumerate(text.splitlines(), start=1):
                match = _PY_SYMBOL.match(line)
                if match:
                    hits.append(
                        SymbolHit(
                            path=entry.path,
                            name=match.group("name"),
                            kind=match.group("kind"),
                            line=index,
                        )
                    )
        return hits
