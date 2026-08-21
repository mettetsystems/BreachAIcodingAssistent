from pathlib import Path
from subprocess import CompletedProcess

import pytest

from breach_hardware import PrivilegedContainersForbidden, RuntimeUnavailable
from breach_podman import PodmanRuntime


def _ok_runner(argv: list[str] | tuple[str, ...]) -> CompletedProcess[str]:
    return CompletedProcess(list(argv), 0, "podman version 5.4.0", "")


@pytest.mark.asyncio
async def test_missing_podman_is_unavailable() -> None:
    runtime = PodmanRuntime(which=lambda _name: None, runner=_ok_runner)
    assert runtime.available() is False
    info = await runtime.inspect()
    assert info.available is False
    assert info.engine == "podman"


@pytest.mark.asyncio
async def test_inspect_uses_version_without_building_images() -> None:
    calls: list[list[str]] = []

    def runner(argv: list[str] | tuple[str, ...]) -> CompletedProcess[str]:
        calls.append(list(argv))
        return CompletedProcess(list(argv), 0, "podman version 5.4.0\n", "")

    runtime = PodmanRuntime(executable="/usr/bin/podman", runner=runner)
    assert runtime.available() is True
    info = await runtime.inspect()
    assert info.available is True
    assert info.engine == "podman"
    assert info.version == "podman version 5.4.0"
    assert calls == [["/usr/bin/podman", "--version"]]


def test_compose_argv_is_not_privileged(tmp_path: Path) -> None:
    runtime = PodmanRuntime(executable="/usr/bin/podman", runner=_ok_runner)
    compose = tmp_path / "compose.yaml"
    argv = runtime.compose_argv(compose, ["up", "-d", "--build"])
    assert argv == ["/usr/bin/podman", "compose", "-f", str(compose), "up", "-d", "--build"]
    assert "--privileged" not in argv
    with pytest.raises(PrivilegedContainersForbidden):
        runtime.compose_argv(compose, ["up", "--privileged"])
    with pytest.raises(PrivilegedContainersForbidden):
        runtime.compose_argv(compose, ["up", "--privileged=true"])


def test_compose_without_binary_raises(tmp_path: Path) -> None:
    runtime = PodmanRuntime(which=lambda _name: None, runner=_ok_runner)
    with pytest.raises(RuntimeUnavailable):
        runtime.compose_argv(tmp_path / "compose.yaml", ["up"])
