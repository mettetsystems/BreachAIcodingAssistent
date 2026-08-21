from pathlib import Path

from breach_context import FilesystemTextSearcher, RepoEntryKind, RepoMapper


def test_repo_map_skips_ignored_and_finds_symbols(tmp_path: Path) -> None:
    project = tmp_path / "project"
    (project / "app").mkdir(parents=True)
    (project / "app" / "main.py").write_text(
        "def health() -> dict[str, str]:\n    return {'status': 'ok'}\n",
        encoding="utf-8",
    )
    (project / "__pycache__").mkdir()
    (project / "__pycache__" / "main.cpython-312.pyc").write_bytes(b"\x00")
    mapper = RepoMapper()
    entries = mapper.map(project)
    paths = {entry.path for entry in entries}
    assert "app/main.py" in paths
    assert "app" in paths
    assert not any(path.startswith("__pycache__") for path in paths)
    files = [entry for entry in entries if entry.kind is RepoEntryKind.FILE]
    assert files[0].suffix == ".py"
    symbols = mapper.python_symbols(project)
    assert symbols[0].name == "health"
    assert symbols[0].kind == "def"


def test_text_search_finds_literal(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "README.md").write_text("GET /health returns status ok\n", encoding="utf-8")
    hits = FilesystemTextSearcher().search(project, "/health")
    assert hits[0].path == "README.md"
    assert hits[0].line == 1
