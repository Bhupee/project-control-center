"""Route tests for Phase 3 task pages."""

from pathlib import Path
from unittest.mock import patch

import pytest

from app import create_app


def test_global_tasks_route():
    client = create_app().test_client()
    response = client.get("/tasks")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "All Tasks" in body
    assert "Apply filters" in body
    assert "btn-danger" not in body
    assert "delete" not in body.lower() or "no tasks found" in body.lower()


def test_project_tasks_route_not_found():
    client = create_app().test_client()
    response = client.get("/projects/unknown-id/tasks")
    assert response.status_code == 404


def test_dashboard_shows_marker_counts():
    client = create_app().test_client()
    response = client.get("/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "TODO" in body
    assert "FIXME" in body
    assert "BUG" in body


def test_tasks_page_has_no_edit_buttons():
    client = create_app().test_client()
    response = client.get("/tasks")
    body = response.get_data(as_text=True).lower()
    for label in ("edit", "delete", "remove", "rename"):
        assert f">{label}<" not in body
        assert f'"{label}"' not in body or "filter" in body


def test_dashboard_shows_git_status():
    client = create_app().test_client()
    response = client.get("/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Git" in body
    assert "Branch" in body


def test_project_detail_shows_git_section():
    client = create_app().test_client()
    registry = client.application.config["REGISTRY"]
    if not registry:
        pytest.skip("No projects in registry")
    project_id = registry[0]["id"]
    response = client.get(f"/projects/{project_id}")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Git Status" in body


def test_project_git_page():
    client = create_app().test_client()
    registry = client.application.config["REGISTRY"]
    if not registry:
        pytest.skip("No projects in registry")
    project_id = registry[0]["id"]
    response = client.get(f"/projects/{project_id}/git")
    assert response.status_code == 200
    body = response.get_data(as_text=True).lower()
    for label in ("edit", "delete", "remove", "rename"):
        assert f">{label}<" not in body


def test_global_search_route():
    client = create_app().test_client()
    response = client.get("/search")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Search" in body
    assert "Result type" in body
    assert "Search text" in body


def test_global_search_with_query():
    client = create_app().test_client()
    response = client.get("/search?q=TODO")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "result" in body.lower()


def test_project_search_route_not_found():
    client = create_app().test_client()
    response = client.get("/projects/unknown-id/search")
    assert response.status_code == 404


def test_search_page_has_no_edit_buttons():
    client = create_app().test_client()
    response = client.get("/search?q=test")
    body = response.get_data(as_text=True).lower()
    for label in ("edit", "delete", "remove", "rename"):
        assert f">{label}<" not in body
        assert f'"{label}"' not in body or "filter" in body


def test_dashboard_summary_link():
    client = create_app().test_client()
    response = client.get("/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Summary" in body
    assert 'href="/projects/' in body or "project_summary" in body


def test_project_summary_route_not_found():
    client = create_app().test_client()
    response = client.get("/projects/unknown-id/summary")
    assert response.status_code == 404


def test_project_summary_route(sample_project):
    client = create_app().test_client()
    with patch("app.routes.dashboard.load_registry", return_value=[sample_project]):
        response = client.get("/projects/sample/summary")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Project Summary" in body
    assert "Task markers" in body
    assert "Technologies detected" in body
    for label in ("edit", "delete", "remove", "rename"):
        assert f">{label}<" not in body.lower()


def test_project_summary_page_no_secrets(sample_project):
    env_path = Path(sample_project["path"]) / ".env"
    env_path.write_text("password=super_secret_value\n")
    client = create_app().test_client()
    with patch("app.routes.dashboard.load_registry", return_value=[sample_project]):
        response = client.get("/projects/sample/summary")
    body = response.get_data(as_text=True)
    assert "super_secret_value" not in body
    env_path.unlink(missing_ok=True)
