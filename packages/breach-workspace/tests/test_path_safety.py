from pathlib import Path

import pytest

from breach_workspace import PathEscapeError, resolve_inside, workspace_root_for


def test_relative_path_stays_inside(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    root.mkdir()
    nested = resolve_inside(root, "project/app/main.py")
    assert nested.is_relative_to(root.resolve())
    assert nested.name == "main.py"


def test_parent_escape_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    root.mkdir()
    with pytest.raises(PathEscapeError):
        resolve_inside(root, "../secret.txt")


def test_absolute_path_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    root.mkdir()
    with pytest.raises(PathEscapeError):
        resolve_inside(root, "/etc/passwd")


def test_symlink_escape_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "ws"
    project = root / "project"
    project.mkdir(parents=True)
    outside = tmp_path / "outside.txt"
    outside.write_text("nope", encoding="utf-8")
    link = project / "leak"
    link.symlink_to(outside)
    with pytest.raises(PathEscapeError):
        resolve_inside(project, "leak")


def test_job_id_cannot_escape_jobs_root(tmp_path: Path) -> None:
    jobs = tmp_path / "jobs"
    jobs.mkdir()
    with pytest.raises(PathEscapeError):
        workspace_root_for(jobs, "../other")
    with pytest.raises(PathEscapeError):
        workspace_root_for(jobs, "a/b")
    assert workspace_root_for(jobs, "2026-08-20_ab123").is_relative_to(jobs.resolve())
