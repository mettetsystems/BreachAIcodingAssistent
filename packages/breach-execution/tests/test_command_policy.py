import pytest

from breach_domain import NetworkPolicy
from breach_execution import CommandDeniedError, assert_command_allowed


def test_allowlist_accepts_python() -> None:
    name = assert_command_allowed(
        ["python", "-c", "print(1)"],
        NetworkPolicy(),
        "coding",
        local_only=True,
    )
    assert name == "python"


def test_shell_and_curl_are_denied() -> None:
    policy = NetworkPolicy()
    with pytest.raises(CommandDeniedError):
        assert_command_allowed(["bash", "-c", "ls"], policy, "coding", local_only=True)
    with pytest.raises(CommandDeniedError):
        assert_command_allowed(["curl", "https://example.com"], policy, "coding", local_only=True)
    with pytest.raises(CommandDeniedError):
        assert_command_allowed(["/bin/python"], policy, "coding", local_only=True)
    with pytest.raises(CommandDeniedError):
        assert_command_allowed(["pip", "install", "flask"], policy, "coding", local_only=True)


def test_local_only_disables_network_even_if_policy_enabled() -> None:
    policy = NetworkPolicy(coding_network="enabled")
    with pytest.raises(CommandDeniedError):
        assert_command_allowed(["curl", "https://example.com"], policy, "coding", local_only=True)
