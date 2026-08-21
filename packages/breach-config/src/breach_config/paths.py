from pathlib import Path
from typing import Protocol

STATE_DIR_NAME = "state"
SQLITE_FILENAME = "breach.sqlite"
APP_DIR_NAME = "BreachSDE"
JOBS_DIR_NAME = "jobs"
RUN_DIR_NAME = "run"


class PathProvider(Protocol):
    def documents_dir(self) -> Path: ...


class MockPathProvider:
    def __init__(self, documents: Path) -> None:
        self._documents = documents

    def documents_dir(self) -> Path:
        return self._documents


def data_root_from_documents(documents: Path) -> Path:
    return documents / APP_DIR_NAME


def jobs_root(data_root: Path) -> Path:
    return data_root / JOBS_DIR_NAME


def run_dir(data_root: Path) -> Path:
    return data_root / RUN_DIR_NAME


def sqlite_path(data_root: Path) -> Path:
    return data_root / STATE_DIR_NAME / SQLITE_FILENAME


def resolve_data_root(provider: PathProvider, override: Path | None = None) -> Path:
    if override is not None:
        return override.expanduser()
    return data_root_from_documents(provider.documents_dir())
