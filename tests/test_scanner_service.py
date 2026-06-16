"""Tests for the file system scanner service."""
import os
import tempfile
from pathlib import Path

import pytest

from app.services.scanner_service import scan_directory, flatten_tree


@pytest.fixture
def sample_project(tmp_path):
    """Create a sample project directory structure."""
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("# main\n# TODO: add tests\n")
    (tmp_path / "src" / "utils.py").write_text("# utils\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_main.py").write_text("# tests\n")
    (tmp_path / "README.md").write_text("# Sample\n")
    (tmp_path / "requirements.txt").write_text("fastapi\n")
    (tmp_path / ".env").write_text("SECRET=123\n")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "big_file.js").write_text("x" * 100)
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "__pycache__" / "main.cpython-311.pyc").write_bytes(b"\x00" * 50)
    return tmp_path


class TestScanDirectory:
    def test_missing_path(self, tmp_path):
        missing = tmp_path / "nonexistent"
        result = scan_directory(missing)
        assert result["exists"] is False
        assert "does not exist" in result["error"]

    def test_basic_scan(self, sample_project):
        result = scan_directory(sample_project)
        assert result["exists"] is True
        assert result["file_count"] >= 5
        assert result["folder_count"] >= 2
        assert result["error"] is None

    def test_ignored_folders_skipped(self, sample_project):
        result = scan_directory(sample_project, ignored_folders=["node_modules", "__pycache__"])
        # node_modules and __pycache__ contents should NOT be in the tree
        tree_str = str(result["tree"])
        assert "big_file.js" not in tree_str
        assert "cpython" not in tree_str

    def test_important_files_detected(self, sample_project):
        result = scan_directory(sample_project)
        important = result["important_files"]
        assert any("README.md" in f for f in important)
        assert any("requirements.txt" in f for f in important)

    def test_protected_files_detected(self, sample_project):
        result = scan_directory(sample_project)
        protected = result["protected_files"]
        assert any(".env" in f for f in protected)

    def test_file_count_accurate(self, tmp_path):
        (tmp_path / "a.py").write_text("a")
        (tmp_path / "b.py").write_text("b")
        (tmp_path / "c.txt").write_text("c")
        result = scan_directory(tmp_path)
        assert result["file_count"] == 3

    def test_recent_files_returned(self, sample_project):
        result = scan_directory(sample_project)
        assert len(result["recent_files"]) > 0
        assert "path" in result["recent_files"][0]

    def test_permission_denied_handled(self, tmp_path):
        restricted = tmp_path / "restricted"
        restricted.mkdir(mode=0o000)
        try:
            result = scan_directory(tmp_path)
            # Should not crash
            assert result is not None
        finally:
            restricted.chmod(0o755)


class TestFlattenTree:
    def test_flatten(self, sample_project):
        result = scan_directory(sample_project)
        flat = flatten_tree(result["tree"])
        names = [n["name"] for n in flat]
        assert "README.md" in names
        assert "main.py" in names
