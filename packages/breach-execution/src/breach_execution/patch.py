from __future__ import annotations

from pathlib import Path

from breach_execution.errors import PatchError
from breach_workspace.errors import PathEscapeError
from breach_workspace.paths import resolve_inside


def apply_unified_diff(project_root: Path, diff: str) -> list[str]:
    """Apply a unified diff to files under project_root only."""
    text = diff.replace("\r\n", "\n")
    if not text.strip():
        raise PatchError("empty patch")
    changed: list[str] = []
    for header, body in _split_files(text):
        relative = _target_path(header)
        try:
            path = resolve_inside(project_root, relative)
        except PathEscapeError as exc:
            raise PatchError(str(exc)) from exc
        original = path.read_text(encoding="utf-8") if path.is_file() else ""
        updated = _apply_hunks(original, body, relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(updated, encoding="utf-8")
        changed.append(relative)
    if not changed:
        raise PatchError("patch did not mention any files")
    return changed


def _split_files(diff: str) -> list[tuple[str, str]]:
    chunks: list[tuple[str, str]] = []
    header_lines: list[str] = []
    body_lines: list[str] = []
    seen_plus = False
    for line in diff.splitlines():
        if line.startswith("--- ") and seen_plus:
            chunks.append(("\n".join(header_lines), "\n".join(body_lines)))
            header_lines = [line]
            body_lines = []
            seen_plus = False
        elif line.startswith("--- "):
            header_lines = [line]
            body_lines = []
            seen_plus = False
        elif line.startswith("+++ "):
            header_lines.append(line)
            seen_plus = True
        elif header_lines:
            body_lines.append(line)
    if header_lines:
        chunks.append(("\n".join(header_lines), "\n".join(body_lines)))
    return chunks


def _target_path(header: str) -> str:
    plus = next((line for line in header.splitlines() if line.startswith("+++ ")), "")
    if not plus:
        raise PatchError("patch file header missing +++ line")
    raw = plus[4:].split("\t", 1)[0].strip()
    if raw.startswith("b/"):
        raw = raw[2:]
    if not raw or raw == "/dev/null":
        raise PatchError("patch target path is missing")
    return raw


def _apply_hunks(original: str, body: str, relative: str) -> str:
    source = original.splitlines()
    cursor = 0
    output: list[str] = []
    hunks = _parse_hunks(body)
    for old_start, hunk_lines in hunks:
        if old_start > 0:
            take_until = old_start - 1
            if take_until < cursor or take_until > len(source):
                raise PatchError(f"hunk start out of range in {relative}")
            output.extend(source[cursor:take_until])
            cursor = take_until
        for kind, text in hunk_lines:
            if kind == " ":
                if cursor >= len(source) or source[cursor] != text:
                    raise PatchError(f"context mismatch in {relative}")
                output.append(text)
                cursor += 1
            elif kind == "-":
                if cursor >= len(source) or source[cursor] != text:
                    raise PatchError(f"removal mismatch in {relative}")
                cursor += 1
            else:
                output.append(text)
    output.extend(source[cursor:])
    newline = "\n" if original.endswith("\n") or not original else "\n"
    if not output:
        return ""
    return "\n".join(output) + newline


def _parse_hunks(body: str) -> list[tuple[int, list[tuple[str, str]]]]:
    hunks: list[tuple[int, list[tuple[str, str]]]] = []
    current_start = 0
    current_lines: list[tuple[str, str]] | None = None
    for line in body.splitlines():
        if line.startswith("@@"):
            if current_lines is not None:
                hunks.append((current_start, current_lines))
            current_start = _hunk_old_start(line)
            current_lines = []
        elif (
            current_lines is None
            or line.startswith("\\")
            or line.startswith("diff ")
            or line.startswith("index ")
        ):
            continue
        elif line[:1] in {" ", "+", "-"}:
            current_lines.append((line[:1], line[1:]))
        else:
            raise PatchError(f"unrecognized patch line: {line}")
    if current_lines is not None:
        hunks.append((current_start, current_lines))
    if not hunks:
        raise PatchError("patch contained no hunks")
    return hunks


def _hunk_old_start(header: str) -> int:
    for part in header.split():
        if part.startswith("-") and len(part) > 1 and part[1].isdigit():
            return int(part[1:].split(",", 1)[0])
    raise PatchError(f"invalid hunk header: {header}")
