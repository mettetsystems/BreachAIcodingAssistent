import os
from pathlib import Path

import pytest
import yaml

from breach_config import find_repo_root
from breach_hardware import PrivilegedContainersForbidden
from breach_podman import PodmanRuntime

REQUIRED_API_COPIES = (
    "packages/breach-reporting",
    "packages/breach-hardware",
    "adapters/nvidia",
    "adapters/podman",
    "apps/api",
)


def _root() -> Path:
    root = find_repo_root()
    assert root is not None
    return root


def test_containerfiles_and_compose_are_unprivileged() -> None:
    root = _root()
    api = (root / "infra" / "containers" / "Containerfile.api").read_text(encoding="utf-8")
    web = (root / "infra" / "containers" / "Containerfile.web").read_text(encoding="utf-8")
    compose_path = root / "infra" / "compose" / "compose.yaml"
    compose = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    assert "--privileged" not in api
    assert "--privileged" not in web
    assert "USER breach" in api
    assert "BREACH_PROFILE=cpu" in api
    assert "18780" in api
    for package in REQUIRED_API_COPIES:
        assert package in api
    assert compose["services"]["api"]["privileged"] is False
    assert compose["services"]["web"]["privileged"] is False
    assert compose["services"]["api"]["environment"]["BREACH_PROFILE"] == "cpu"
    assert "127.0.0.1:18780:18780" in compose["services"]["api"]["ports"]
    assert "127.0.0.1:18781:8080" in compose["services"]["web"]["ports"]
    assert compose["services"]["api"]["volumes"][0].endswith(":Z")
    nginx = (root / "infra" / "containers" / "nginx.conf").read_text(encoding="utf-8")
    for location in ("/health", "/jobs", "/prompts", "/models", "/hardware", "/config"):
        assert location in nginx


def test_podman_compose_argv_rejects_privileged(tmp_path: Path) -> None:
    runtime = PodmanRuntime(executable="/usr/bin/podman")
    compose = tmp_path / "compose.yaml"
    argv = runtime.compose_argv(compose, ["up", "-d"])
    assert argv[:2] == ["/usr/bin/podman", "compose"]
    assert "--privileged" not in argv
    with pytest.raises(PrivilegedContainersForbidden):
        runtime.compose_argv(compose, ["up", "--privileged"])


@pytest.mark.skipif(
    os.environ.get("BREACH_BUILD_CONTAINERS") != "1",
    reason="live Podman image builds are opt-in via BREACH_BUILD_CONTAINERS=1",
)
def test_live_container_builds_when_opted_in() -> None:
    from shutil import which

    from breach_cli.process import run_command

    root = _root()
    podman = which("podman")
    if podman is None:
        pytest.skip("podman not on PATH")
    api = run_command(
        [
            podman,
            "build",
            "-f",
            str(root / "infra" / "containers" / "Containerfile.api"),
            "-t",
            "localhost/breach-sde-api:e2e",
            str(root),
        ],
        cwd=root,
    )
    assert api == 0
    web = run_command(
        [
            podman,
            "build",
            "-f",
            str(root / "infra" / "containers" / "Containerfile.web"),
            "-t",
            "localhost/breach-sde-web:e2e",
            str(root),
        ],
        cwd=root,
    )
    assert web == 0
