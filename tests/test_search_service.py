"""Tests for Phase 5 search service."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import MAX_FILE_PREVIEW_BYTES
from app.services.file_utils import is_protected_file
from app.services.search_service import (
    MAX_SEARCH_RESULTS,
    make_snippet,
    search_file_contents,
    search_filenames,
    search_project_names,
    search_projects,
    search_tasks,
)
from app.services.security import mask_secrets, normalize_relative_path


@pytest.fixture
def search_project(tmp_path) -> dict:
    src = tmp_path / "src"
    src.mkdir()
    (src / "config.py").write_text("UNIQUE_CONFIG_MARKER = True\n")
    (src / "readme.md").write_text("# Sample readme\n")
    (src / "notes.txt").write_text("plain text with searchable_phrase_xyz inside\n")
    (src / "app.py").write_text("# TODO: searchable_task_marker_xyz\n")
    (src / ".env").write_text("password=super_secret_env_value_xyz\n")
    (src / "binary_like.py").write_bytes(b"TODO\x00\xff searchable_binary_xyz")
    (tmp_path / "registry.json").write_text('{"TODO": "protected registry"}\n')

    ignored = tmp_path / "node_modules" / "ignored.js"
    ignored.parent.mkdir()
    ignored.write_text("// TODO: ignored_folder_marker_xyz\n")

    return {
        "id": "search-fixture",
        "name": "Searchable Alpha Project",
        "path": str(tmp_path),
        "project_type": "Python",
        "description": "Contains searchable_phrase_xyz for content tests",
        "tags": ["alpha", "demo"],
    }


def test_project_name_search(search_project):
    results = search_project_names([search_project], "alpha")
    assert len(results) == 1
    assert results[0].result_type == "project"
    assert results[0].project_name == "Searchable Alpha Project"
    assert results[0].snippet


def test_filename_search(search_project):
    results = search_filenames(Path(search_project["path"]), search_project, "config")
    assert any(r.file_path == "src/config.py" for r in results)
    assert all(r.result_type == "filename" for r in results)


def test_file_content_search(search_project):
    results = search_file_contents(Path(search_project["path"]), search_project, "searchable_phrase_xyz")
    assert len(results) >= 1
    match = next(r for r in results if r.file_path == "src/notes.txt")
    assert match.result_type == "file_content"
    assert match.line_number == 1
    assert "searchable_phrase_xyz" in match.snippet


def test_task_text_search(search_project):
    results = search_tasks(Path(search_project["path"]), search_project, "searchable_task_marker_xyz")
    assert len(results) >= 1
    assert results[0].result_type == "task"
    assert results[0].file_path == "src/app.py"
    assert results[0].line_number == 1


def test_protected_files_skipped(search_project):
    filename_results = search_filenames(Path(search_project["path"]), search_project, "env")
    content_results = search_file_contents(
        Path(search_project["path"]), search_project, "super_secret_env_value_xyz"
    )
    assert not any(r.file_path.endswith(".env") for r in filename_results)
    assert content_results == []
    assert is_protected_file(Path(search_project["path"]) / "src" / ".env")


def test_ignored_folders_skipped(search_project):
    content_results = search_file_contents(
        Path(search_project["path"]), search_project, "ignored_folder_marker_xyz"
    )
    task_results = search_tasks(Path(search_project["path"]), search_project, "ignored_folder_marker_xyz")
    assert content_results == []
    assert task_results == []


def test_binary_files_skipped(search_project):
    content_results = search_file_contents(
        Path(search_project["path"]), search_project, "searchable_binary_xyz"
    )
    task_results = search_tasks(Path(search_project["path"]), search_project, "searchable_binary_xyz")
    assert content_results == []
    assert task_results == []


def test_large_files_skipped(tmp_path, search_project):
    large_file = tmp_path / "src" / "large.py"
    large_file.write_text("# TODO: large_file_marker_xyz\n" + ("x" * (MAX_FILE_PREVIEW_BYTES + 1)))
    content_results = search_file_contents(Path(search_project["path"]), search_project, "large_file_marker_xyz")
    task_results = search_tasks(Path(search_project["path"]), search_project, "large_file_marker_xyz")
    assert content_results == []
    assert task_results == []


def test_result_limit_works(tmp_path):
    for index in range(MAX_SEARCH_RESULTS + 5):
        (tmp_path / f"shared_limit_marker_{index}.txt").write_text("content\n")
    project = {
        "id": "limit",
        "name": "Limit Project",
        "path": str(tmp_path),
        "project_type": "Python",
    }
    results, truncated = search_projects([project], "shared_limit_marker", result_type="filename")
    assert len(results) == MAX_SEARCH_RESULTS
    assert truncated is True


def test_snippets_are_generated(search_project):
    results = search_file_contents(Path(search_project["path"]), search_project, "searchable_phrase_xyz")
    assert results
    assert all(r.snippet for r in results)


def test_secrets_masked_in_snippets():
    raw = "api_key=super_secret_value_12345"
    masked = make_snippet(raw, "api_key")
    assert "super_secret_value_12345" not in masked
    assert "api_key=***" in masked
    assert mask_secrets("token: mytoken123456") == "token=***"


def test_missing_project_path_handled():
    project = {
        "id": "missing",
        "name": "Missing Path Project",
        "path": "/nonexistent/path/for/search",
        "project_type": "Python",
    }
    results, truncated = search_projects([project], "anything")
    assert results == []
    assert truncated is False


def test_empty_search_handled(search_project):
    results, truncated = search_projects([search_project], "")
    assert results == []
    assert truncated is False

    results, truncated = search_projects([search_project], "   ")
    assert results == []
    assert truncated is False


def test_path_traversal_blocked():
    with pytest.raises(ValueError, match="Path traversal"):
        normalize_relative_path("../etc/passwd")


def test_search_filters_by_result_type(search_project):
    results, _ = search_projects([search_project], "searchable", result_type="project")
    assert results
    assert all(r.result_type == "project" for r in results)

    results, _ = search_projects([search_project], "config", result_type="filename")
    assert results
    assert all(r.result_type == "filename" for r in results)


def test_search_filters_by_project_type(search_project):
    other = {
        "id": "other",
        "name": "Other",
        "path": "/tmp/unused",
        "project_type": "JavaScript",
    }
    results, _ = search_projects(
        [search_project, other],
        "alpha",
        project_type="Python",
    )
    assert results
    assert all(r.project_type == "Python" for r in results)
