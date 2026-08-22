from __future__ import annotations

import shutil
from datetime import UTC, datetime
from pathlib import Path

from breach_domain import Workspace
from breach_workspace.errors import FileToolError
from breach_workspace.paths import (
    WorkspaceLayout,
    ensure_job_id_component,
    layout_for,
    resolve_inside,
    workspace_root_for,
)

MAX_READ_BYTES = 256_000


class WorkspaceService:
    """Creates isolated job directories. File tools never leave the workspace."""

    def __init__(self, jobs_root: Path) -> None:
        self._jobs_root = jobs_root

    @property
    def jobs_root(self) -> Path:
        return self._jobs_root

    def create(self, job_id: str) -> Workspace:
        root = workspace_root_for(self._jobs_root, job_id)
        layout = layout_for(root)
        for directory in (
            layout.root,
            layout.project,
            layout.artifacts,
            layout.logs,
            layout.snapshots,
        ):
            directory.mkdir(parents=True, exist_ok=True)
        return Workspace(workspace_id=job_id, job_id=job_id, root=root)

    def get(self, job_id: str) -> Workspace:
        root = workspace_root_for(self._jobs_root, job_id)
        if not root.is_dir():
            raise FileNotFoundError(f"workspace not found: {job_id}")
        return Workspace(workspace_id=job_id, job_id=job_id, root=root)

    def layout(self, workspace: Workspace) -> WorkspaceLayout:
        return layout_for(workspace.root)

    def snapshot(self, workspace: Workspace, name: str | None = None) -> Path:
        layout = self.layout(workspace)
        label = ensure_job_id_component(name or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ"))
        destination = resolve_inside(layout.snapshots, label)
        if destination.exists():
            raise FileToolError(f"snapshot already exists: {label}")
        shutil.copytree(layout.project, destination)
        return destination

    def seed_project_from(self, *, source_job_id: str, destination_job_id: str) -> Workspace:
        """Copy prior iteration project/ into a new job workspace."""
        source = self.get(source_job_id)
        destination = self.create(destination_job_id)
        source_layout = self.layout(source)
        dest_layout = self.layout(destination)
        if dest_layout.project.exists():
            shutil.rmtree(dest_layout.project)
        if source_layout.project.is_dir():
            shutil.copytree(source_layout.project, dest_layout.project)
        else:
            dest_layout.project.mkdir(parents=True, exist_ok=True)
        return destination

    def list_snapshots(self, workspace: Workspace) -> list[str]:
        layout = self.layout(workspace)
        if not layout.snapshots.is_dir():
            return []
        names = [path.name for path in layout.snapshots.iterdir() if path.is_dir()]
        return sorted(names)

    def list_project_files(self, workspace: Workspace) -> list[str]:
        layout = self.layout(workspace)
        files: list[str] = []
        if not layout.project.is_dir():
            return files
        for path in sorted(layout.project.rglob("*")):
            if path.is_file():
                files.append(path.relative_to(layout.project).as_posix())
        return files

    def read_file(self, workspace: Workspace, relative: str) -> str:
        path = resolve_inside(self.layout(workspace).project, relative)
        if not path.is_file():
            raise FileToolError(f"file not found: {relative}")
        data = path.read_bytes()
        if len(data) > MAX_READ_BYTES:
            raise FileToolError(f"file exceeds {MAX_READ_BYTES} bytes: {relative}")
        return data.decode("utf-8")

    def create_file(self, workspace: Workspace, relative: str, content: str = "") -> Path:
        path = resolve_inside(self.layout(workspace).project, relative)
        if path.exists():
            raise FileToolError(f"file already exists: {relative}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def write_file(self, workspace: Workspace, relative: str, content: str) -> Path:
        path = resolve_inside(self.layout(workspace).project, relative)
        if path.exists() and path.is_dir():
            raise FileToolError(f"cannot write directory: {relative}")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path
