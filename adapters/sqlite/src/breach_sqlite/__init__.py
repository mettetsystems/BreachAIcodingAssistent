from __future__ import annotations

import asyncio
from pathlib import Path

from breach_sqlite.configuration import SqliteConfigurationRepository
from breach_sqlite.database import SqliteDatabase
from breach_sqlite.events import SqliteEventRepository
from breach_sqlite.jobs import SqliteJobRepository
from breach_sqlite.prompts import SqlitePromptRepository
from breach_sqlite.sessions import SqliteSessionRepository
from breach_storage import JobService, SessionService, StorageHealth


class SqliteStorageHealth:
    def __init__(self, database: SqliteDatabase) -> None:
        self._db = database

    async def ping(self) -> bool:
        return await asyncio.to_thread(self._db.ping)


class SqliteStores:
    def __init__(self, path: Path) -> None:
        self.database = SqliteDatabase(path)
        self.jobs = SqliteJobRepository(self.database)
        self.events = SqliteEventRepository(self.database)
        self.prompts = SqlitePromptRepository(self.database)
        self.sessions = SqliteSessionRepository(self.database)
        self.configuration = SqliteConfigurationRepository(self.database)
        self.health: StorageHealth = SqliteStorageHealth(self.database)

    def job_service(self) -> JobService:
        return JobService(self.jobs, self.events, self.health)

    def session_service(self, jobs: JobService | None = None) -> SessionService:
        return SessionService(self.sessions, jobs or self.job_service())

    def close(self) -> None:
        self.database.close()


def open_sqlite_stores(path: Path) -> SqliteStores:
    return SqliteStores(path)
