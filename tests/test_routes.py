"""Route tests for Flask pages."""

from pathlib import Path

FORBIDDEN_LABELS = ("edit", "delete", "remove", "rename")


def _assert_no_forbidden_buttons(body: str) -> None:
    lower = body.lower()
    for label in FORBIDDEN_LABELS:
        assert f">{label}<" not in lower
        assert f">{label} project<" not in lower


def test_global_tasks_route(client):
    response = client.get("/tasks")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "All Tasks" in body
    assert "Apply filters" in body
    assert "btn-danger" not in body


def test_project_tasks_route_not_found(client):
    response = client.get("/projects/unknown-id/tasks")
    assert response.status_code == 404


def test_dashboard_shows_marker_counts(client, sample_project):
    response = client.get("/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "TODO" in body
    assert sample_project["name"] in body


def test_tasks_page_has_no_edit_buttons(client):
    response = client.get("/tasks")
    _assert_no_forbidden_buttons(response.get_data(as_text=True))


def test_dashboard_shows_git_status(client, sample_project):
    response = client.get("/")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Git" in body
    assert "Branch" in body


def test_project_detail_shows_git_section(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Git Status" in body


def test_project_git_page(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/git")
    assert response.status_code == 200
    _assert_no_forbidden_buttons(response.get_data(as_text=True))


def test_global_search_route(client):
    response = client.get("/search")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Search" in body
    assert "Result type" in body


def test_global_search_with_query(client, sample_project):
    response = client.get("/search?q=TODO")
    assert response.status_code == 200
    assert "result" in response.get_data(as_text=True).lower()


def test_project_search_route_not_found(client):
    response = client.get("/projects/unknown-id/search")
    assert response.status_code == 404


def test_search_page_has_no_edit_buttons(client):
    response = client.get("/search?q=test")
    _assert_no_forbidden_buttons(response.get_data(as_text=True))


def test_dashboard_summary_link(client, sample_project):
    response = client.get("/")
    body = response.get_data(as_text=True)
    assert "Summary" in body


def test_project_summary_route_not_found(client):
    response = client.get("/projects/unknown-id/summary")
    assert response.status_code == 404


def test_project_summary_route(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/summary")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "Project Summary" in body
    assert "Task markers" in body
    _assert_no_forbidden_buttons(body)


def test_project_summary_page_no_secrets(client, sample_project, sample_project_path):
    env_path = Path(sample_project_path) / ".env"
    env_path.write_text("password=super_secret_value\n")
    response = client.get(f"/projects/{sample_project['id']}/summary")
    body = response.get_data(as_text=True)
    assert "super_secret_value" not in body
    env_path.unlink(missing_ok=True)


def test_routes_load_projects_from_sqlite(client, sample_project):
    response = client.get("/")
    assert response.status_code == 200
    assert sample_project["name"].encode() in response.data


def test_dashboard_registration_link(client):
    response = client.get("/")
    body = response.get_data(as_text=True)
    assert "Add Project Registration" in body or "projects/add" in body


def test_dashboard_tree_link(client, sample_project):
    response = client.get("/")
    body = response.get_data(as_text=True)
    assert "Tree" in body


def test_project_detail_tree_link(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}")
    body = response.get_data(as_text=True)
    assert "View File Tree" in body


def test_project_file_route_not_found(client):
    response = client.get("/projects/unknown-id/file", query_string={"path": "x.txt"})
    assert response.status_code == 404


def test_project_file_route_renders(client, sample_project):
    response = client.get(
        f"/projects/{sample_project['id']}/file",
        query_string={"path": "src/app.py"},
    )
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "File Viewer" in body
    for label in ("edit file", "save file", "delete file", "rename file", "download file"):
        assert label not in body.lower()
    for tag in (">edit<", ">save<", ">delete<", ">rename<", ">download<"):
        assert tag not in body.lower()
