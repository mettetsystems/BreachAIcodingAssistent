from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, ConfigDict

from breach_workspace.errors import PathEscapeError

PROJECT_DIR = "project"
ARTIFACTS_DIR = "artifacts"
LOGS_DIR = "logs"
SNAPSHOTS_DIR = "snapshots"


class WorkspaceLayout(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    root: Path
    project: Path
    artifacts: Path
    logs: Path
    snapshots: Path


def layout_for(root: Path) -> WorkspaceLayout:
    return WorkspaceLayout(
        root=root,
        project=root / PROJECT_DIR,
        artifacts=root / ARTIFACTS_DIR,
        logs=root / LOGS_DIR,
        snapshots=root / SNAPSHOTS_DIR,
    )


def ensure_job_id_component(job_id: str) -> str:
    candidate = job_id.strip()
    if not candidate or candidate in {".", ".."} or Path(candidate).name != candidate:
        raise PathEscapeError(f"illegal job_id for workspace path: {job_id!r}")
    if "/" in candidate or "\\" in candidate:
        raise PathEscapeError(f"illegal job_id for workspace path: {job_id!r}")
    return candidate


def workspace_root_for(jobs_root: Path, job_id: str) -> Path:
    safe_id = ensure_job_id_component(job_id)
    root = jobs_root.resolve()
    target = (root / safe_id).resolve()
    if not target.is_relative_to(root):
        raise PathEscapeError(f"workspace root escaped jobs directory: {job_id}")
    return target


def resolve_inside(root: Path, relative: str | Path) -> Path:
    """Resolve `relative` and require it stay under `root` (follows symlinks)."""
    if isinstance(relative, str) and ("\x00" in relative or relative.strip() == ""):
        raise PathEscapeError("path must be a non-empty relative path")
    raw = Path(relative)
    if raw.is_absolute():
        raise PathEscapeError("absolute paths are not allowed")
    base = root.resolve()
    resolved = (base / raw).resolve()
    if not resolved.is_relative_to(base):
        raise PathEscapeError(f"path escaped workspace: {relative}")
    return resolved
