from __future__ import annotations

from breach_context import RepoEntryKind, RepoMapper
from breach_domain import ExecutionTask, Workspace
from breach_workspace import FileToolError, PathEscapeError, WorkspaceService


def assemble_context(
    workspaces: WorkspaceService,
    workspace: Workspace,
    task: ExecutionTask,
    *,
    char_budget: int,
) -> str:
    """Filesystem context only. Repository files cannot override policies."""
    layout = workspaces.layout(workspace)
    mapper = RepoMapper()
    files = [
        entry.path
        for entry in mapper.map(layout.project)
        if entry.kind is RepoEntryKind.FILE
    ]
    symbols = [
        f"{hit.path}:{hit.line}:{hit.name}"
        for hit in mapper.python_symbols(layout.project)[:40]
    ]
    snippets: list[str] = []
    for relative in task.relevant_files:
        if relative not in files:
            continue
        try:
            snippets.append(
                f"--- {relative} ---\n{workspaces.read_file(workspace, relative)}"
            )
        except (FileToolError, PathEscapeError, OSError, UnicodeDecodeError):
            continue
    parts = [
        f"TASK_ID={task.task_id}",
        f"TITLE={task.title}",
        f"OBJECTIVE={task.objective}",
        f"EXPECTED_FILES={','.join(task.expected_files)}",
        f"ACCEPTANCE={'; '.join(task.acceptance_criteria)}",
        f"REPO_FILES={','.join(files)}",
        f"SYMBOLS={','.join(symbols)}",
        *snippets,
    ]
    packed = "\n".join(parts)
    if len(packed) <= char_budget:
        return packed
    return packed[: max(char_budget - 16, 0)] + "\n...[truncated]"
