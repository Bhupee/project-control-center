"""Tests for search service."""

import tempfile
from pathlib import Path

from app.services.search_service import global_search, search_filenames, search_projects


def test_filename_search():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "config.py").write_text("x")
        (Path(tmp) / "readme.md").write_text("x")
        results = search_filenames(tmp, "Proj", "config", [])
        assert any("config.py" in r["match"] for r in results)


def test_content_search():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "app.py").write_text("def unique_search_term_xyz(): pass")
        from app.services.search_service import search_file_contents
        results = search_file_contents(tmp, "Proj", "unique_search_term", [], [".py"])
        assert len(results) >= 1


def test_protected_files_skipped_in_search():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / ".env").write_text("unique_secret_value_xyz")
        from app.services.search_service import search_file_contents
        results = search_file_contents(tmp, "Proj", "unique_secret_value", [], [".env"])
        assert len(results) == 0


def test_project_name_search():
    projects = [{"id": 1, "name": "Alpha", "path": "/a", "description": "test", "tags": "", "is_active": True}]
    results = search_projects(projects, "alpha")
    assert len(results) == 1
