"""Tests for the search service."""
from pathlib import Path
import pytest

from app.services.search_service import search_projects


@pytest.fixture
def projects_dir(tmp_path):
    proj1 = tmp_path / "project_alpha"
    proj1.mkdir()
    (proj1 / "README.md").write_text("# Alpha Project\nThis is the alpha project.\n")
    (proj1 / "main.py").write_text("# Main module\n# TODO: implement search\ndef run(): pass\n")
    (proj1 / ".env").write_text("SECRET=abc\n")  # should be excluded

    proj2 = tmp_path / "project_beta"
    proj2.mkdir()
    (proj2 / "README.md").write_text("# Beta Project\nThis is the beta project.\n")
    (proj2 / "config.py").write_text("DATABASE_URL = 'sqlite:///beta.db'\n")
    node_mod = proj2 / "node_modules"
    node_mod.mkdir()
    (node_mod / "package.js").write_text("// TODO: this should be ignored\n")

    return [
        {"id": 1, "name": "Alpha", "path": str(proj1)},
        {"id": 2, "name": "Beta", "path": str(proj2)},
    ]


class TestSearchProjects:
    def test_filename_search(self, projects_dir):
        results = search_projects(projects_dir, "README", search_contents=False)
        assert len(results) >= 2
        assert all(r["match_type"] == "filename" for r in results)

    def test_content_search(self, projects_dir):
        results = search_projects(projects_dir, "alpha project", search_filenames=False)
        assert len(results) >= 1
        assert any("alpha" in r["snippet"].lower() for r in results)

    def test_protected_files_excluded(self, projects_dir):
        results = search_projects(projects_dir, "SECRET")
        paths = [r["file_path"] for r in results]
        assert not any(".env" in p for p in paths)

    def test_ignored_folders_excluded(self, projects_dir):
        results = search_projects(projects_dir, "TODO", ignored_folders=["node_modules"])
        paths = [r["file_path"] for r in results]
        assert not any("node_modules" in p for p in paths)

    def test_empty_query_returns_empty(self, projects_dir):
        results = search_projects(projects_dir, "")
        assert results == []

    def test_no_match_returns_empty(self, projects_dir):
        results = search_projects(projects_dir, "xyzzy_no_match_12345")
        assert results == []

    def test_missing_project_path_skipped(self, tmp_path):
        projects = [{"id": 1, "name": "Ghost", "path": str(tmp_path / "nope")}]
        results = search_projects(projects, "anything")
        assert results == []

    def test_result_has_required_fields(self, projects_dir):
        results = search_projects(projects_dir, "project")
        assert len(results) > 0
        r = results[0]
        assert "project_id" in r
        assert "project_name" in r
        assert "match_type" in r
        assert "file_path" in r
        assert "snippet" in r
