from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from breach_reporting.handoff import HANDOFF_FILENAME
from breach_reporting.schemas import MANIFEST_FILENAME, REPORT_FILENAME, JobReportInput
from breach_workspace.paths import WorkspaceLayout


def write_report_artifacts(
    layout: WorkspaceLayout,
    markdown: str,
    report: JobReportInput,
) -> dict[str, Path]:
    layout.artifacts.mkdir(parents=True, exist_ok=True)
    report_path = layout.artifacts / REPORT_FILENAME
    manifest_path = layout.artifacts / MANIFEST_FILENAME
    report_path.write_text(markdown, encoding="utf-8")
    payload: dict[str, Any] = {
        "job_id": report.job_id,
        "title": report.title,
        "status": report.status,
        "planning_route": report.planning_route,
        "models_used": report.models_used,
        "tasks_completed": report.tasks_completed,
        "repairs": report.repairs,
        "test_results": report.test_results,
    }
    manifest_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return {"report": report_path, "manifest": manifest_path}


def write_handoff_artifact(layout: WorkspaceLayout, markdown: str) -> Path:
    layout.artifacts.mkdir(parents=True, exist_ok=True)
    path = layout.artifacts / HANDOFF_FILENAME
    path.write_text(markdown, encoding="utf-8")
    return path


def read_report(layout: WorkspaceLayout) -> str | None:
    path = layout.artifacts / REPORT_FILENAME
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")


def read_handoff(layout: WorkspaceLayout) -> str | None:
    path = layout.artifacts / HANDOFF_FILENAME
    if not path.is_file():
        return None
    return path.read_text(encoding="utf-8")
