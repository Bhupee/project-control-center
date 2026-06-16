"""Tests for mindmap service."""

import tempfile
from pathlib import Path

from app.config import DEFAULT_IGNORED_FOLDERS, DEFAULT_TEXT_EXTENSIONS
from app.services.mindmap_service import export_mindmap, generate_mindmap


def test_mermaid_generation():
    with tempfile.TemporaryDirectory() as tmp:
        Path(tmp, "README.md").write_text("# Test")
        mindmap = generate_mindmap(
            tmp, "TestProject", "General", DEFAULT_IGNORED_FOLDERS, DEFAULT_TEXT_EXTENSIONS
        )
        assert mindmap.startswith("mindmap")
        assert "TestProject" in mindmap
        assert "TODO" in mindmap


def test_mindmap_export(tmp_path):
    mindmap = "mindmap\n  root((Test))"
    path = export_mindmap(mindmap, "Test Project")
    assert path.exists()
    assert path.read_text() == mindmap
