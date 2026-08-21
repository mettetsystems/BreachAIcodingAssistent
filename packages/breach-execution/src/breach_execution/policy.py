from __future__ import annotations

from pathlib import Path

from breach_domain import NetworkPolicy
from breach_execution.errors import CommandDeniedError
from breach_execution.schemas import CommandPurpose

SHELL_NAMES = frozenset(
    {"sh", "bash", "zsh", "fish", "dash", "cmd", "cmd.exe", "powershell", "pwsh"}
)
NETWORK_NAMES = frozenset({"curl", "wget", "ssh", "scp", "sftp", "nc", "ncat", "telnet"})
DESTRUCTIVE_NAMES = frozenset(
    {
        "rm",
        "dd",
        "sudo",
        "su",
        "chmod",
        "chown",
        "kill",
        "pkill",
        "mount",
        "umount",
        "mkfs",
        "reboot",
        "shutdown",
        "format",
        "git",
    }
)
INSTALL_NAMES = frozenset({"pip", "pip3", "npm", "pnpm", "yarn", "uv"})
ALLOWED_NAMES = frozenset({"python", "python3", "pytest", "ruff", "mypy"})


def program_name(argv: list[str]) -> str:
    if not argv:
        raise CommandDeniedError("command argv is empty")
    raw = argv[0]
    name = Path(raw).name
    if name != raw or name in {".", ".."} or "/" in raw or "\\" in raw:
        raise CommandDeniedError("program must be a bare command name")
    return name.lower()


def effective_network_mode(
    policy: NetworkPolicy,
    purpose: CommandPurpose,
    *,
    local_only: bool,
) -> str:
    if local_only:
        return "disabled"
    if purpose == "testing":
        return policy.testing_network
    return policy.coding_network


def assert_command_allowed(
    argv: list[str],
    policy: NetworkPolicy,
    purpose: CommandPurpose,
    *,
    local_only: bool,
) -> str:
    name = program_name(argv)
    if name in SHELL_NAMES:
        raise CommandDeniedError("shell interpreters are not allowed")
    if name in DESTRUCTIVE_NAMES:
        raise CommandDeniedError(f"destructive command is not allowed: {name}")
    network = effective_network_mode(policy, purpose, local_only=local_only)
    if name in NETWORK_NAMES and network == "disabled":
        raise CommandDeniedError(f"network command blocked by policy: {name}")
    if name in INSTALL_NAMES and (
        not policy.dependency_download or network == "disabled"
    ):
        raise CommandDeniedError(f"dependency download is not allowed: {name}")
    if name not in ALLOWED_NAMES:
        raise CommandDeniedError(f"command not on allowlist: {name}")
    extra = {arg.lower() for arg in argv[1:]}
    if "-m" in argv and any(token in {"pip", "http.server"} for token in extra):
        raise CommandDeniedError("python module is not allowed")
    return name
