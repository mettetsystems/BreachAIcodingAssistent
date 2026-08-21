from __future__ import annotations


class HardwareError(Exception):
    """Base error for hardware and runtime adapters."""


class PrivilegedContainersForbidden(HardwareError):
    """Containers must not start with --privileged."""


class RuntimeUnavailable(HardwareError):
    """The configured container engine is not on PATH."""
