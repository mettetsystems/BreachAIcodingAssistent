from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class RuntimeInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    engine: str = Field(min_length=1)
    available: bool
    version: str | None = None
    rootless: bool | None = None


class ContainerRuntime(Protocol):
    def available(self) -> bool: ...

    async def inspect(self) -> RuntimeInfo: ...

    def compose_argv(self, compose_file: Path, extra: Sequence[str]) -> list[str]: ...
