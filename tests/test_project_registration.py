"""Tests for project registration metadata routes."""

from __future__ import annotations

from app.registry import get_project_by_slug, load_registry


def test_project_creation_via_form(client, sample_project_path):
    response = client.post(
        "/projects/add",
        data={
            "name": "New Registration",
            "path": str(sample_project_path),
            "project_type": "Python",
            "description": "Created in test",
            "tags": "demo, test",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    project = get_project_by_slug("new-registration")
    assert project is not None
    assert project["name"] == "New Registration"
    assert "demo" in project["tags"]


def test_project_metadata_update_only(client, sample_project):
    slug = sample_project["id"]
    original_path = sample_project["path"]
    response = client.post(
        f"/projects/{slug}/manage",
        data={
            "name": "Updated Display Name",
            "project_type": "Testing",
            "description": "Updated description",
            "tags": "updated",
            "is_active": "on",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    updated = get_project_by_slug(slug)
    assert updated["name"] == "Updated Display Name"
    assert updated["project_type"] == "Testing"
    assert updated["path"] == original_path
    assert updated["id"] == slug


def test_inactive_project_excluded_from_active_list(client, sample_project):
    from app.registry import update_project_metadata

    slug = sample_project["id"]
    update_project_metadata(slug, is_active=False)
    active = load_registry(active_only=True)
    assert not any(p["id"] == slug for p in active)
    all_projects = load_registry(active_only=False)
    assert any(p["id"] == slug for p in all_projects)


def test_registration_pages_have_no_forbidden_buttons(client, sample_project):
    for url in ("/projects/add", f"/projects/{sample_project['id']}/manage"):
        response = client.get(url)
        body = response.get_data(as_text=True).lower()
        for label in (
            "delete project",
            "remove project",
            "rename project",
            "move project",
            "clone project",
            "archive project",
            "edit file",
            "delete file",
            "edit project",
        ):
            assert label not in body


def test_manage_page_shows_registration_wording(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/manage")
    body = response.get_data(as_text=True)
    assert "Manage Project Registration Metadata" in body
    assert "Save Registration Metadata" in body


def test_add_page_shows_registration_wording(client):
    response = client.get("/projects/add")
    body = response.get_data(as_text=True)
    assert "Add Project Registration" in body
