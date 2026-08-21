from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

from breach_domain import Workspace
from breach_workspace import WorkspaceService

LOG_NAME = "agent_log.jsonl"


def append_agent_log(
    workspaces: WorkspaceService,
    workspace: Workspace,
    payload: dict[str, Any],
) -> None:
    layout = workspaces.layout(workspace)
    path = layout.artifacts / LOG_NAME
    record = {"timestamp": datetime.now(UTC).isoformat(), **payload}
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
