from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path

from breach_cli.process import run_command
from breach_cli.repo import with_pythonpath
from breach_config import load_app_config
from breach_hardware import PrivilegedContainersForbidden, RuntimeUnavailable
from breach_podman import PodmanRuntime

PID_FILE = Path(".run") / "api.pid"
COMPOSE_FILE = Path("infra") / "compose" / "compose.yaml"


def _pid_path(repo: Path) -> Path:
    return repo / PID_FILE


def _read_pid(repo: Path) -> int | None:
    path = _pid_path(repo)
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8").strip()
    if not text.isdigit():
        return None
    return int(text)


def _pid_is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _terminate(pid: int) -> None:
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], check=False)
        return
    os.kill(pid, signal.SIGTERM)


def _compose(repo: Path, extra: list[str]) -> int:
    runtime = PodmanRuntime()
    try:
        argv = runtime.compose_argv(repo / COMPOSE_FILE, extra)
    except RuntimeUnavailable:
        print("podman not found")
        return 1
    except PrivilegedContainersForbidden as exc:
        print(str(exc))
        return 1
    return run_command(argv, cwd=repo)


def cmd_run(repo: Path, *, compose: bool = False) -> int:
    config = load_app_config(repo_root=repo)
    if compose:
        return _compose(repo, ["up", "-d", "--build"])

    existing = _read_pid(repo)
    if existing is not None and _pid_is_running(existing):
        print(f"already running pid={existing}")
        return 1

    pid_path = _pid_path(repo)
    pid_path.parent.mkdir(parents=True, exist_ok=True)
    env = with_pythonpath(repo)
    proc = subprocess.Popen(  # noqa: S603 — argv list, not shell
        [
            sys.executable,
            "-m",
            "uvicorn",
            "breach_api.main:app",
            "--host",
            config.api_host,
            "--port",
            str(config.api_port),
        ],
        cwd=repo,
        env=env,
    )
    pid_path.write_text(str(proc.pid), encoding="utf-8")
    print(f"api listening on http://{config.api_host}:{config.api_port} pid={proc.pid}")
    return 0


def cmd_stop(repo: Path, *, compose: bool = False) -> int:
    if compose:
        return _compose(repo, ["down"])

    pid = _read_pid(repo)
    path = _pid_path(repo)
    if pid is None:
        print("not running")
        return 0
    if _pid_is_running(pid):
        _terminate(pid)
        print(f"stopped pid={pid}")
    else:
        print("stale pid file")
    if path.is_file():
        path.unlink()
    return 0
