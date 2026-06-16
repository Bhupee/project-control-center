"""Tests for scanner service."""

import tempfile
from pathlib import Path

from app.config import DEFAULT_IGNORED_FOLDERS
from app.services.scanner_service import scan_project


def test_file_folder_count():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "src").mkdir()
        (root / "src" / "main.py").write_text("print('hi')")
        (root / "README.md").write_text("# Test")
        result = scan_project(str(root), DEFAULT_IGNORED_FOLDERS)
        assert result["file_count"] == 2
        assert result["folder_count"] == 1
        assert result["path_exists"]


def test_ignored_folders_skipped():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "node_modules").mkdir()
        (root / "node_modules" / "pkg.js").write_text("x")
        (root / "app.py").write_text("x")
        result = scan_project(str(root), DEFAULT_IGNORED_FOLDERS)
        assert result["file_count"] == 1


def test_important_files_detected():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "README.md").write_text("# Hi")
        (root / "requirements.txt").write_text("fastapi")
        result = scan_project(str(root), DEFAULT_IGNORED_FOLDERS)
        names = {f["name"] for f in result["important_files"]}
        assert "README.md" in names
        assert "requirements.txt" in names


def test_missing_path_handled():
    result = scan_project("/nonexistent/path/xyz123")
    assert not result["path_exists"]
    assert result["path_error"] is not None
