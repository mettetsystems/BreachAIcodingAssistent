from __future__ import annotations

import os
import signal
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

from breach_cli.process import npm_executable, run_command
from breach_cli.repo import with_pythonpath
from breach_config import load_app_config
from breach_hardware import PrivilegedContainersForbidden, RuntimeUnavailable
from breach_podman import PodmanRuntime

API_PID_FILE = Path(".run") / "api.pid"
WEB_PID_FILE = Path(".run") / "web.pid"
COMPOSE_FILE = Path("infra") / "compose" / "compose.yaml"
WEB_DIR = Path("apps") / "web"


def _pid_path(repo: Path, relative: Path) -> Path:
    return repo / relative


def _read_pid(repo: Path, relative: Path) -> int | None:
    path = _pid_path(repo, relative)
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
        subprocess.run(["taskkill", "/PID", str(pid), "/F", "/T"], check=False)
        return
    try:
        os.killpg(pid, signal.SIGTERM)
    except (ProcessLookupError, PermissionError, OSError):
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            return


def _write_pid(repo: Path, relative: Path, pid: int) -> None:
    path = _pid_path(repo, relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(pid), encoding="utf-8")


def _clear_pid(repo: Path, relative: Path) -> None:
    path = _pid_path(repo, relative)
    if path.is_file():
        path.unlink()


def _stop_pid_file(repo: Path, relative: Path, label: str) -> None:
    pid = _read_pid(repo, relative)
    if pid is None:
        print(f"{label} not running")
        _clear_pid(repo, relative)
        return
    if _pid_is_running(pid):
        _terminate(pid)
        print(f"stopped {label} pid={pid}")
    else:
        print(f"stale {label} pid file")
    _clear_pid(repo, relative)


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


def _web_origin_display(web_origin: str) -> str:
    parsed = urlparse(web_origin)
    if parsed.scheme and parsed.netloc:
        return f"{parsed.scheme}://{parsed.netloc}"
    return web_origin


def _spawn(
    argv: list[str],
    *,
    cwd: Path,
    env: dict[str, str] | None = None,
) -> subprocess.Popen[bytes]:
    if sys.platform == "win32":
        return subprocess.Popen(argv, cwd=cwd, env=env)  # noqa: S603
    return subprocess.Popen(argv, cwd=cwd, env=env, start_new_session=True)  # noqa: S603


def _start_api(repo: Path, *, host: str, port: int) -> subprocess.Popen[bytes]:
    return _spawn(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "breach_api.main:app",
            "--host",
            host,
            "--port",
            str(port),
        ],
        cwd=repo,
        env=with_pythonpath(repo),
    )


def _start_web(repo: Path) -> subprocess.Popen[bytes]:
    web = repo / WEB_DIR
    if not (web / "package.json").is_file():
        raise FileNotFoundError(f"web app missing at {web}")
    if not (web / "node_modules").is_dir():
        raise FileNotFoundError(
            "web dependencies missing; run `python scripts/breachctl.py build` first"
        )
    return _spawn(
        [npm_executable(), "run", "dev", "--", "--host", "127.0.0.1", "--port", "18781"],
        cwd=web,
    )


def cmd_run(repo: Path, *, compose: bool = False) -> int:
    config = load_app_config(repo_root=repo)
    if compose:
        return _compose(repo, ["up", "-d", "--build"])

    api_pid = _read_pid(repo, API_PID_FILE)
    web_pid = _read_pid(repo, WEB_PID_FILE)
    if api_pid is not None and _pid_is_running(api_pid):
        print(f"api already running pid={api_pid}")
        return 1
    if web_pid is not None and _pid_is_running(web_pid):
        print(f"web already running pid={web_pid}")
        return 1

    api_proc = _start_api(repo, host=config.api_host, port=config.api_port)
    _write_pid(repo, API_PID_FILE, api_proc.pid)
    print(f"api listening on http://{config.api_host}:{config.api_port} pid={api_proc.pid}")

    try:
        web_proc = _start_web(repo)
    except (FileNotFoundError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        _terminate(api_proc.pid)
        _clear_pid(repo, API_PID_FILE)
        return 1

    if web_proc.poll() is not None:
        print("web failed to start", file=sys.stderr)
        _terminate(api_proc.pid)
        _clear_pid(repo, API_PID_FILE)
        return 1

    _write_pid(repo, WEB_PID_FILE, web_proc.pid)
    print(f"web listening on {_web_origin_display(config.web_origin)} pid={web_proc.pid}")
    return 0


def cmd_stop(repo: Path, *, compose: bool = False) -> int:
    if compose:
        return _compose(repo, ["down"])

    _stop_pid_file(repo, WEB_PID_FILE, "web")
    _stop_pid_file(repo, API_PID_FILE, "api")
    return 0
