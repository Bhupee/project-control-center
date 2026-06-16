"""Tests for the Mermaid mindmap generation service."""
from pathlib import Path
import pytest

from app.services.mindmap_service import generate_mindmap, save_mindmap, _safe_label


@pytest.fixture
def project(tmp_path):
    (tmp_path / "README.md").write_text("# Sample Project\n")
    (tmp_path / "requirements.txt").write_text("fastapi\n")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.py").write_text("from fastapi import FastAPI\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_main.py").write_text("def test_x(): pass\n")
    return tmp_path


class TestGenerateMindmap:
    def test_starts_with_mindmap(self, project):
        result = generate_mindmap(1, "My Project", project, "Backend / FastAPI")
        assert result.startswith("mindmap")

    def test_contains_project_name(self, project):
        result = generate_mindmap(1, "My Project", project, "Backend / FastAPI")
        assert "My Project" in result

    def test_missing_project_handled(self, tmp_path):
        missing = tmp_path / "nope"
        result = generate_mindmap(1, "Missing", missing, "General")
        assert "mindmap" in result
        assert "Missing" in result

    def test_stats_included(self, project):
        result = generate_mindmap(1, "Test", project, "General")
        assert "Files:" in result

    def test_no_crash_on_empty_project(self, tmp_path):
        result = generate_mindmap(1, "Empty", tmp_path, "General")
        assert "mindmap" in result


class TestSaveMindmap:
    def test_saves_file(self, tmp_path):
        from app.config import EXPORTS_DIR
        content = "mindmap\n  root((Test))\n"
        out = save_mindmap("Test Project", content)
        assert out.exists()
        assert out.read_text() == content
        assert out.suffix == ".mmd"

    def test_safe_filename(self, tmp_path):
        out = save_mindmap("My Special Project! 2026", "mindmap\n")
        assert out.exists()
        assert " " not in out.name
        assert "!" not in out.name


class TestSafeLabel:
    def test_removes_parens(self):
        assert "(" not in _safe_label("name(sub)")

    def test_removes_brackets(self):
        assert "[" not in _safe_label("name[0]")

    def test_truncates_long_label(self):
        long = "x" * 100
        assert len(_safe_label(long)) <= 60
