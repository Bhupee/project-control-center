"""Tests for the file viewer service."""
from pathlib import Path

import pytest

from app.services.file_service import get_file_info


@pytest.fixture
def project_root(tmp_path):
    (tmp_path / "main.py").write_text("print('hello')\n# TODO: do something\n")
    (tmp_path / "README.md").write_text("# Project\n\nThis is a sample project.\n")
    (tmp_path / ".env").write_text("SECRET_KEY=super_secret\nDB_PASS=password123\n")
    (tmp_path / "binary.bin").write_bytes(b"\x00\x01\x02\x03" * 50)
    (tmp_path / "subdir").mkdir()
    (tmp_path / "subdir" / "util.py").write_text("# util module\n")
    return tmp_path


class TestGetFileInfo:
    def test_safe_text_file(self, project_root):
        info = get_file_info(project_root, "main.py")
        assert info["error"] is None
        assert info["content"] is not None
        assert "print" in info["content"]
        assert info["is_protected"] is False

    def test_protected_file_hidden(self, project_root):
        info = get_file_info(project_root, ".env")
        assert info["is_protected"] is True
        assert info["content"] is None
        assert "Protected" in (info["warning"] or "")

    def test_binary_file_not_previewed(self, project_root):
        info = get_file_info(project_root, "binary.bin")
        assert info["content"] is None
        # Either binary flag or extension mismatch
        assert info["is_binary"] or info["warning"] is not None

    def test_missing_file_error(self, project_root):
        info = get_file_info(project_root, "nonexistent.py")
        assert info["error"] is not None
        assert info["content"] is None

    def test_path_traversal_blocked(self, project_root):
        info = get_file_info(project_root, "../../etc/passwd")
        assert info["error"] is not None
        assert info["content"] is None

    def test_directory_path_error(self, project_root):
        info = get_file_info(project_root, "subdir")
        assert info["error"] is not None

    def test_too_large_file_blocked(self, project_root):
        big_file = project_root / "big.py"
        big_file.write_text("x = 1\n" * 10000)
        info = get_file_info(project_root, "big.py", max_bytes=100)
        assert info["is_too_large"] is True
        assert info["content"] is None

    def test_markdown_flag_set(self, project_root):
        info = get_file_info(project_root, "README.md")
        assert info["is_markdown"] is True
        assert info["content"] is not None

    def test_subdir_file_accessible(self, project_root):
        info = get_file_info(project_root, "subdir/util.py")
        assert info["error"] is None
        assert info["content"] is not None
