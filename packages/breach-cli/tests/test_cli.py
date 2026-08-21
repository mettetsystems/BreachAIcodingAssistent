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
