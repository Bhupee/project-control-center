"""Tests for task/TODO extraction service."""
from pathlib import Path

import pytest

from app.services.task_service import extract_tasks, _detect_priority


@pytest.fixture
def project_with_tasks(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    (src / "main.py").write_text(
        "# main module\n"
        "# TODO: Add input validation\n"
        "# FIXME: Memory leak in close() method\n"
        "# BUG: Race condition in thread pool\n"
        "# HACK: Using sleep to fix timing\n"
        "# NOTE: This is important context\n"
        "# REVIEW: Check this logic\n"
        "# WARNING: This approach is deprecated\n"
        "x = 1\n"
    )
    (src / "utils.py").write_text(
        "# TODO HIGH: Critical performance issue\n"
        "# TODO P1: Fix authentication bypass\n"
        "# TODO MEDIUM: Improve error messages\n"
        "# TODO LOW: Refactor for readability\n"
    )
    (tmp_path / ".env").write_text("SECRET=123\n")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "lib.js").write_text("// TODO: This should be ignored\n")
    return tmp_path


class TestExtractTasks:
    def test_all_markers_found(self, project_with_tasks):
        tasks = extract_tasks(1, "Test", project_with_tasks)
        markers = {t["marker"] for t in tasks}
        assert "TODO" in markers
        assert "FIXME" in markers
        assert "BUG" in markers
        assert "HACK" in markers
        assert "NOTE" in markers
        assert "REVIEW" in markers
        assert "WARNING" in markers

    def test_line_numbers_correct(self, project_with_tasks):
        tasks = extract_tasks(1, "Test", project_with_tasks)
        todo_tasks = [t for t in tasks if t["marker"] == "TODO" and "Add input" in t["text"]]
        assert len(todo_tasks) == 1
        assert todo_tasks[0]["line_number"] == 2

    def test_protected_files_skipped(self, project_with_tasks):
        tasks = extract_tasks(1, "Test", project_with_tasks)
        paths = [t["file_path"] for t in tasks]
        assert not any(".env" in p for p in paths)

    def test_ignored_folders_skipped(self, project_with_tasks):
        tasks = extract_tasks(1, "Test", project_with_tasks, ignored_folders=["node_modules"])
        paths = [t["file_path"] for t in tasks]
        assert not any("node_modules" in p for p in paths)

    def test_missing_path_returns_empty(self, tmp_path):
        missing = tmp_path / "nope"
        tasks = extract_tasks(1, "Test", missing)
        assert tasks == []

    def test_task_has_required_fields(self, project_with_tasks):
        tasks = extract_tasks(1, "TestProject", project_with_tasks)
        assert len(tasks) > 0
        t = tasks[0]
        assert "project_id" in t
        assert "project_name" in t
        assert "marker" in t
        assert "priority" in t
        assert "file_path" in t
        assert "line_number" in t
        assert "text" in t
        assert t["project_id"] == 1
        assert t["project_name"] == "TestProject"


class TestDetectPriority:
    def test_high_priority(self):
        assert _detect_priority("HIGH: critical fix needed") == "High"
        assert _detect_priority("P1 authentication bypass") == "High"
        assert _detect_priority("CRITICAL security issue") == "High"

    def test_medium_priority(self):
        assert _detect_priority("MEDIUM: improve performance") == "Medium"
        assert _detect_priority("P2 cleanup") == "Medium"

    def test_low_priority(self):
        assert _detect_priority("LOW: minor refactor") == "Low"
        assert _detect_priority("P3: nice to have") == "Low"

    def test_normal_priority(self):
        assert _detect_priority("Add unit tests") == "Normal"
        assert _detect_priority("Update documentation") == "Normal"
