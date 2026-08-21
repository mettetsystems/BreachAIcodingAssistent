from pathlib import Path

import pytest

from breach_workspace import FileToolError, PathEscapeError, WorkspaceService


def test_create_layout_and_file_tools(tmp_path: Path) -> None:
    service = WorkspaceService(tmp_path / "jobs")
    workspace = service.create("job-1")
    layout = service.layout(workspace)
    assert layout.project.is_dir()
    assert layout.snapshots.is_dir()
    service.create_file(workspace, "app/main.py", "print('ok')\n")
    assert service.read_file(workspace, "app/main.py") == "print('ok')\n"
    service.write_file(workspace, "app/main.py", 'print("health")\n')
    assert service.list_project_files(workspace) == ["app/main.py"]
    snap = service.snapshot(workspace, "before")
    assert (snap / "app" / "main.py").is_file()
    assert service.list_snapshots(workspace) == ["before"]


def test_write_cannot_leave_project(tmp_path: Path) -> None:
    service = WorkspaceService(tmp_path / "jobs")
    workspace = service.create("job-1")
    with pytest.raises(PathEscapeError):
        service.write_file(workspace, "../artifacts/escape.txt", "nope")
    assert not (workspace.root / "artifacts" / "escape.txt").exists()


def test_create_file_does_not_overwrite(tmp_path: Path) -> None:
    service = WorkspaceService(tmp_path / "jobs")
    workspace = service.create("job-1")
    service.create_file(workspace, "README.md", "v1")
    with pytest.raises(FileToolError):
        service.create_file(workspace, "README.md", "v2")
    assert service.read_file(workspace, "README.md") == "v1"
