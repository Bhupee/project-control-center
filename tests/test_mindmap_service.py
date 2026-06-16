"""Tests for Phase 9 Mermaid project mindmap."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.services.mindmap_service import (
    export_mindmap_to_file,
    generate_mindmap_for_project,
    sanitize_export_filename,
)


FORBIDDEN_LABELS = (
    "edit file",
    "save file",
    "delete file",
    "rename file",
    "remove project",
    ">edit<",
    ">delete<",
    ">rename<",
)


def _assert_no_forbidden_buttons(body: str) -> None:
    lower = body.lower()
    for label in FORBIDDEN_LABELS:
        assert label not in lower


@pytest.fixture
def mindmap_project(tmp_path) -> dict:
    root = tmp_path / "demo"
    src = root / "src"
    docs = root / "docs"
    src.mkdir(parents=True)
    docs.mkdir()
    (root / "README.md").write_text("# Demo\n")
    (root / "TODO.md").write_text("- item\n")
    (root / "requirements.txt").write_text("flask\n")
    (root / "pyproject.toml").write_text("[project]\nname='demo'\n")
    (src / "main.py").write_text("# TODO: finish\n# FIXME: refactor\n# BUG: edge case\n# HACK: temp\n# NOTE: docs\n")
    (root / ".env").write_text("password=super_secret_value\n")
    return {
        "id": "mindmap-demo",
        "name": "Mindmap Demo",
        "path": str(root),
        "project_type": "Python",
    }


def test_mindmap_route_exists(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/mindmap")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Project Mindmap" in body
    assert "mindmap" in body.lower()


def test_mindmap_route_not_found(client):
    response = client.get("/projects/unknown-id/mindmap")
    assert response.status_code == 404


def test_mermaid_source_generated(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert result["source"].startswith("mindmap")
    assert "root((" in result["source"]


def test_project_name_in_mindmap(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert "Mindmap Demo" in result["source"]


def test_technologies_in_mindmap(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert "Technologies" in result["source"]
    assert "Python" in result["source"]


def test_important_files_in_mindmap(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert "Important files" in result["source"]
    assert "README.md" in result["source"]
    assert "requirements.txt" in result["source"]


def test_task_counts_in_mindmap(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert "Task markers" in result["source"]
    assert "TODO 1" in result["source"]
    assert "FIXME 1" in result["source"]
    assert "BUG 1" in result["source"]
    assert "HACK 1" in result["source"]
    assert "NOTE 1" in result["source"]


def test_git_status_in_mindmap(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert "Git" in result["source"]


def test_risk_indicators_in_mindmap(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert "Risk indicators" in result["source"]


def test_protected_contents_not_exposed(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert "super_secret_value" not in result["source"]
    assert "password=" not in result["source"]


def test_export_saved_under_exports_dir(mindmap_project, tmp_path):
    export_dir = tmp_path / "exports" / "mindmaps"
    result = generate_mindmap_for_project(mindmap_project)
    export_path = export_mindmap_to_file(
        mindmap_project,
        result["source"],
        export_dir=export_dir,
    )
    assert export_path.exists()
    assert export_path.suffix == ".mmd"
    assert export_path.read_text(encoding="utf-8") == result["source"]
    assert "exports" in str(export_path)
    assert "mindmaps" in str(export_path)


def test_export_route_writes_to_exports_dir(client, sample_project, tmp_path, monkeypatch):
    export_dir = tmp_path / "mindmaps"
    monkeypatch.setattr("app.config.MINDMAP_EXPORT_DIR", export_dir)

    response = client.get(f"/projects/{sample_project['id']}/mindmap/export")
    assert response.status_code == 200
    assert response.mimetype.startswith("text/")
    files = list(export_dir.glob("*.mmd"))
    assert len(files) == 1
    assert files[0].read_text(encoding="utf-8").startswith("mindmap")


def test_unsafe_project_name_sanitized_for_export():
    project = {"id": "../../evil", "name": "../../evil"}
    assert sanitize_export_filename(project) == "evil"
    assert ".." not in sanitize_export_filename(project)


def test_unsafe_project_name_sanitized_for_export_special_chars():
    project = {"id": "my project!", "name": "My Project!"}
    assert sanitize_export_filename(project) == "my_project"


def test_no_forbidden_buttons(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/mindmap")
    _assert_no_forbidden_buttons(response.get_data(as_text=True))


def test_missing_project_path_handled(client, app):
    from app.registry import create_project

    project = create_project(
        name="Missing Mindmap",
        path="/nonexistent/mindmap/path",
        project_type="General",
    )
    response = client.get(f"/projects/{project['id']}/mindmap")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "does not exist" in body.lower()
    assert "mindmap" in body.lower()


def test_documentation_files_in_mindmap(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert "Documentation" in result["source"]
    assert "README.md" in result["source"]
    assert "TODO.md" in result["source"]
    assert "docs/" in result["source"]


def test_top_level_folders_in_mindmap(mindmap_project):
    result = generate_mindmap_for_project(mindmap_project)
    assert "Top-level folders" in result["source"]
    assert "src" in result["source"]
    assert "docs" in result["source"]


def test_mindmap_page_has_copy_and_export(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/mindmap")
    body = response.get_data(as_text=True)
    assert "Copy Mermaid source" in body
    assert "Download .mmd" in body
    assert f"/projects/{sample_project['id']}/mindmap/export" in body


def test_mindmap_links_to_detail_and_summary(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/mindmap")
    body = response.get_data(as_text=True)
    assert "Project detail" in body
    assert "Project summary" in body
