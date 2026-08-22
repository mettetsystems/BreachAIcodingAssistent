from pathlib import Path

import pytest

from breach_cli.inspect import cmd_config, cmd_doctor, cmd_models
from breach_cli.main import build_parser, main
from breach_cli.repo import require_repo_root
from breach_config import find_repo_root


def test_find_repo_root_from_nested_path() -> None:
    nested = Path(__file__).resolve()
    root = find_repo_root(nested)
    assert root is not None
    assert (root / "pyproject.toml").is_file()
    assert require_repo_root(nested) == root


def test_parser_has_phase1_commands() -> None:
    help_text = build_parser().format_help()
    for command in ("doctor", "build", "test", "run", "stop", "status", "models", "config"):
        assert command in help_text


def test_unknown_command_exits() -> None:
    with pytest.raises(SystemExit):
        main(["not-a-command"])


def test_build_bootstrap_imports_without_third_party_deps() -> None:
    """Fresh-venv `breach build` must load without PyYAML/platformdirs/pydantic."""
    import builtins
    import importlib
    import sys

    blocked = {
        "yaml",
        "platformdirs",
        "pydantic",
        "pydantic_settings",
        "pydantic_core",
    }
    real_import = builtins.__import__

    def guarded_import(name: str, globals=None, locals=None, fromlist=(), level=0):  # noqa: ANN001
        root = name.split(".", 1)[0]
        if root in blocked:
            raise ModuleNotFoundError(name)
        return real_import(name, globals, locals, fromlist, level)

    def should_clear(mod: str) -> bool:
        root = mod.split(".", 1)[0]
        return root in blocked or root in {"breach_cli", "breach_config", "breach_domain"}

    for mod in [name for name in list(sys.modules) if should_clear(name)]:
        del sys.modules[mod]

    builtins.__import__ = guarded_import
    try:
        main_mod = importlib.import_module("breach_cli.main")
        build_mod = importlib.import_module("breach_cli.build")
        repo_mod = importlib.import_module("breach_cli.repo")
        assert callable(main_mod.main)
        assert callable(build_mod.cmd_build)
        assert repo_mod.require_repo_root() is not None
        for name in blocked:
            assert name not in sys.modules
    finally:
        builtins.__import__ = real_import


def test_doctor_passes_without_gpu(capsys: pytest.CaptureFixture[str]) -> None:
    root = find_repo_root()
    assert root is not None
    assert cmd_doctor(root) == 0
    output = capsys.readouterr().out
    assert "python" in output
    assert "hardware" in output
    assert "suggested_profile" in output
    assert "doctor" in output


def test_config_and_models_print_json(capsys: pytest.CaptureFixture[str]) -> None:
    root = find_repo_root()
    assert root is not None
    assert cmd_config(root) == 0
    config_out = capsys.readouterr().out
    assert '"profile"' in config_out
    assert cmd_models(root) == 0
    models_out = capsys.readouterr().out
    assert models_out.strip().startswith("{")
