from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

IGNORE_DIR_NAMES = frozenset(
    {
        ".git",
        ".venv",
        "__pycache__",
        "node_modules",
        "dist",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
    }
)


class RepoEntryKind(StrEnum):
    FILE = "file"
    DIRECTORY = "directory"


class RepoMapEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1)
    kind: RepoEntryKind
    suffix: str = ""
    size: int = Field(default=0, ge=0)


class SymbolHit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1)
    name: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    line: int = Field(ge=1)


class SearchHit(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1)
    line: int = Field(ge=1)
    text: str
