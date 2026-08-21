from __future__ import annotations

from typing import Protocol

from breach_domain import HardwareProfile


class HardwareProvider(Protocol):
    async def detect(self) -> HardwareProfile: ...
