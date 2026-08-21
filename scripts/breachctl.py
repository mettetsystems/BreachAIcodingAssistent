#!/usr/bin/env python3
"""Portable entry point that does not require an installed `breach` script."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_PATHS = (
    ROOT / "packages" / "breach-cli" / "src",
    ROOT / "packages" / "breach-config" / "src",
    ROOT / "packages" / "breach-events" / "src",
    ROOT / "packages" / "breach-storage" / "src",
    ROOT / "packages" / "breach-prompts" / "src",
    ROOT / "packages" / "breach-models" / "src",
    ROOT / "packages" / "breach-planning" / "src",
    ROOT / "packages" / "breach-workspace" / "src",
    ROOT / "packages" / "breach-context" / "src",
    ROOT / "packages" / "breach-execution" / "src",
    ROOT / "packages" / "breach-orchestration" / "src",
    ROOT / "packages" / "breach-agents" / "src",
    ROOT / "packages" / "breach-hardware" / "src",
    ROOT / "packages" / "breach-reporting" / "src",
    ROOT / "packages" / "breach-domain" / "src",
    ROOT / "adapters" / "filesystem" / "src",
    ROOT / "adapters" / "sqlite" / "src",
    ROOT / "adapters" / "promptpiper" / "src",
    ROOT / "adapters" / "openai_compatible" / "src",
    ROOT / "adapters" / "switchyard" / "src",
    ROOT / "adapters" / "nvidia" / "src",
    ROOT / "adapters" / "podman" / "src",
    ROOT / "apps" / "api" / "src",
)
for path in SRC_PATHS:
    sys.path.insert(0, str(path))

from breach_cli.main import main

if __name__ == "__main__":
    raise SystemExit(main())
