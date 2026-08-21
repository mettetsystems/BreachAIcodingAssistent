from __future__ import annotations

import asyncio
import json

from breach_domain import RuntimeConfiguration
from breach_sqlite.codec import runtime_from_json
from breach_sqlite.database import SqliteDatabase

RUNTIME_KEY = "runtime_configuration"


class SqliteConfigurationRepository:
    def __init__(self, database: SqliteDatabase) -> None:
        self._db = database

    async def get(self, key: str) -> str | None:
        def _get() -> str | None:
            with self._db.lock:
                row = self._db.connection.execute(
                    "SELECT value FROM configuration WHERE key = ?",
                    (key,),
                ).fetchone()
            return str(row["value"]) if row is not None else None

        return await asyncio.to_thread(_get)

    async def set(self, key: str, value: str) -> None:
        def _set() -> None:
            with self._db.lock:
                self._db.connection.execute(
                    """
                    INSERT INTO configuration (key, value) VALUES (?, ?)
                    ON CONFLICT(key) DO UPDATE SET value = excluded.value
                    """,
                    (key, value),
                )
                self._db.connection.commit()

        await asyncio.to_thread(_set)

    async def load_runtime(self) -> RuntimeConfiguration | None:
        raw = await self.get(RUNTIME_KEY)
        if raw is None:
            return None
        return runtime_from_json(raw)

    async def save_runtime(self, config: RuntimeConfiguration) -> None:
        await self.set(RUNTIME_KEY, json.dumps(config.model_dump(mode="json")))
