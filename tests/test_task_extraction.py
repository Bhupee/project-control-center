"""Tests for Phase 3 task extraction."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import MAX_FILE_PREVIEW_BYTES
from app.services.file_utils import is_binary_content, is_protected_file, should_skip_file
from app.services.task_extraction import (
    detect_priority,
    extract_tasks_for_project,
    extract_tasks_from_directory,
    extract_tasks_from_file,
    filter_tasks,
)


def test_todo_extraction(sample_project_path, sample_project):
    tasks = extract_tasks_from_directory(
        sample_project_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    markers = {t.marker for t in tasks}
    assert "TODO" in markers
    todo = next(t for t in tasks if t.marker == "TODO" and "pagination" in t.text)
    assert todo.line == 1
    assert todo.file_path == "src/app.py"


def test_fixme_extraction(sample_project_path, sample_project):
    tasks = extract_tasks_from_directory(
        sample_project_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    fixmes = [t for t in tasks if t.marker == "FIXME"]
    assert len(fixmes) >= 1
    assert any("race condition" in t.text for t in fixmes)


def test_bug_extraction(sample_project_path, sample_project):
    tasks = extract_tasks_from_directory(
        sample_project_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    bugs = [t for t in tasks if t.marker == "BUG"]
    assert len(bugs) >= 1
    assert any("null pointer" in t.text for t in bugs)


def test_hack_note_review_warning_extraction(sample_project_path, sample_project):
    tasks = extract_tasks_from_directory(
        sample_project_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    markers = {t.marker for t in tasks}
    assert {"HACK", "NOTE", "REVIEW", "WARNING"}.issubset(markers)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("CRITICAL outage fix", "High"),
        ("P1 deploy blocker", "High"),
        ("HIGH priority item", "High"),
        ("MEDIUM refactor", "Medium"),
        ("P2 cleanup", "Medium"),
        ("LOW priority polish", "Low"),
        ("P3 nice to have", "Low"),
        ("regular task text", "Normal"),
    ],
)
def test_priority_detection(text, expected):
    assert detect_priority(text) == expected


def test_protected_files_skipped(sample_project_path, sample_project):
    tasks = extract_tasks_from_directory(
        sample_project_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    assert not any("registry.json" in t.file_path for t in tasks)
    assert is_protected_file(sample_project_path / "registry.json")


def test_ignored_folders_skipped(sample_project_path, sample_project):
    tasks = extract_tasks_from_directory(
        sample_project_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    assert not any("node_modules" in t.file_path for t in tasks)


def test_binary_files_skipped(sample_project_path, sample_project):
    tasks = extract_tasks_from_directory(
        sample_project_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    assert not any("binary_like.py" in t.file_path for t in tasks)
    assert is_binary_content(b"TODO\x00\xff")


def test_large_files_skipped(tmp_path, sample_project):
    large_file = tmp_path / "large.py"
    large_file.write_text("# TODO: should be skipped due to size\n" + ("x" * (MAX_FILE_PREVIEW_BYTES + 1)))
    assert should_skip_file(large_file, large_file.stat().st_size)

    tasks = extract_tasks_from_file(
        large_file,
        root=tmp_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    assert tasks == []


def test_missing_project_path_handled():
    project = {
        "id": "missing",
        "name": "Missing",
        "path": "/nonexistent/path/that/does/not/exist",
        "project_type": "Python",
    }
    assert extract_tasks_for_project(project) == []


def test_empty_path_handled():
    project = {"id": "empty", "name": "Empty", "path": "", "project_type": "Python"}
    assert extract_tasks_for_project(project) == []


def test_no_tasks_found_handled(tmp_path, sample_project):
    clean = tmp_path / "clean.py"
    clean.write_text("print('hello world')\n")
    tasks = extract_tasks_from_directory(
        tmp_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    assert tasks == []


def test_priority_markers_in_fixture(sample_project_path, sample_project):
    tasks = extract_tasks_from_directory(
        sample_project_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    by_text = {t.text: t.priority for t in tasks if t.file_path == "src/priorities.py"}
    assert by_text["P1: critical path fix"] == "High"
    assert by_text["MEDIUM: refactor later"] == "Medium"
    assert by_text["LOW: minor display glitch"] == "Low"


def test_filter_tasks(sample_project_path, sample_project):
    tasks = extract_tasks_from_directory(
        sample_project_path,
        project_id=sample_project["id"],
        project_name=sample_project["name"],
        project_type=sample_project["project_type"],
    )
    filtered = filter_tasks(tasks, marker="TODO", search="pagination")
    assert len(filtered) == 1
    assert filtered[0].marker == "TODO"
