from __future__ import annotations

import asyncio
import json

from breach_prompts import ImportedPrompt, PromptSummary
from breach_sqlite.database import SqliteDatabase


class SqlitePromptRepository:
    def __init__(self, database: SqliteDatabase) -> None:
        self._db = database

    async def save(self, prompt: ImportedPrompt) -> None:
        body = json.dumps(prompt.model_dump(mode="json"))

        def _save() -> None:
            with self._db.lock:
                self._db.connection.execute(
                    """
                    INSERT INTO imported_prompts (prompt_id, source, title, body_json)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(prompt_id) DO UPDATE SET
                        source = excluded.source,
                        title = excluded.title,
                        body_json = excluded.body_json
                    """,
                    (prompt.prompt_id, prompt.source.value, prompt.title, body),
                )
                self._db.connection.commit()

        await asyncio.to_thread(_save)

    async def get(self, prompt_id: str) -> ImportedPrompt | None:
        def _get() -> ImportedPrompt | None:
            with self._db.lock:
                row = self._db.connection.execute(
                    "SELECT body_json FROM imported_prompts WHERE prompt_id = ?",
                    (prompt_id,),
                ).fetchone()
            if row is None:
                return None
            return ImportedPrompt.model_validate_json(row["body_json"])

        return await asyncio.to_thread(_get)

    async def list_summaries(self) -> list[PromptSummary]:
        def _list() -> list[PromptSummary]:
            with self._db.lock:
                rows = self._db.connection.execute(
                    "SELECT body_json FROM imported_prompts ORDER BY title"
                ).fetchall()
            return [
                ImportedPrompt.model_validate_json(row["body_json"]).summary() for row in rows
            ]

        return await asyncio.to_thread(_list)
