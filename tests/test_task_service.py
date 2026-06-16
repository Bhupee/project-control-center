"""Tests for task extraction service."""

import tempfile
from pathlib import Path

from app.services.task_service import detect_priority, scan_project_tasks


def test_todo_fixme_bug_extraction():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "code.py"
        f.write_text(
            "# TODO: implement feature\n"
            "# FIXME: HIGH - broken parser\n"
            "# BUG: crash on null\n"
            "# HACK: workaround\n"
            "# NOTE: review later\n"
        )
        tasks = scan_project_tasks(tmp, 1, "Test", [], [".py"])
        markers = {t["marker"] for t in tasks}
        assert "TODO" in markers
        assert "FIXME" in markers
        assert "BUG" in markers


def test_priority_detection():
    assert detect_priority("FIXME HIGH priority issue") == "High"
    assert detect_priority("TODO P2 item") == "Medium"
    assert detect_priority("TODO P3 later") == "Low"
    assert detect_priority("TODO normal task") == "Normal"


def test_protected_files_skipped():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / ".env"
        f.write_text("# TODO: should not appear")
        tasks = scan_project_tasks(tmp, 1, "Test", [], [".env"])
        assert len(tasks) == 0
