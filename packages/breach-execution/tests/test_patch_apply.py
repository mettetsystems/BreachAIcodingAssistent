from pathlib import Path

import pytest

from breach_execution import PatchError, apply_unified_diff


def test_apply_unified_diff_replaces_line(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "app.py").write_text("def health():\n    return 'no'\n", encoding="utf-8")
    diff = """--- a/app.py
+++ b/app.py
@@ -1,2 +1,2 @@
 def health():
-    return 'no'
+    return 'ok'
"""
    changed = apply_unified_diff(project, diff)
    assert changed == ["app.py"]
    assert "return 'ok'" in (project / "app.py").read_text(encoding="utf-8")


def test_patch_escape_is_rejected(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    diff = """--- a/../secret.txt
+++ b/../secret.txt
@@ -1 +1 @@
-old
+new
"""
    with pytest.raises(PatchError):
        apply_unified_diff(project, diff)


def test_context_mismatch_is_rejected(tmp_path: Path) -> None:
    project = tmp_path / "project"
    project.mkdir()
    (project / "app.py").write_text("hello\n", encoding="utf-8")
    diff = """--- a/app.py
+++ b/app.py
@@ -1 +1 @@
-goodbye
+ok
"""
    with pytest.raises(PatchError):
        apply_unified_diff(project, diff)
