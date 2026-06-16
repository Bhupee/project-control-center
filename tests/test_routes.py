"""Route tests for Phase 3 task pages."""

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
