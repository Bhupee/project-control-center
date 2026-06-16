"""API endpoint tests for Phase 1.

Tests cover:
  - Health check
  - Project list (with seeded sample data)
  - Project create (success, duplicate, validation)
  - Project get (success, not found)
  - Project delete (success, not found)
  - File tree (sample fallback, filesystem scan, empty fallback)
"""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


# ── Health ────────────────────────────────────────────────────────────────────

def test_health_returns_ok(client: TestClient):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert "version" in body
    assert "project_count" in body
    assert isinstance(body["project_count"], int)


# ── List projects ─────────────────────────────────────────────────────────────

def test_list_projects_returns_three_samples(client: TestClient):
    resp = client.get("/api/projects")
    assert resp.status_code == 200
    projects = resp.json()
    assert isinstance(projects, list)
    assert len(projects) >= 3
    ids = {p["id"] for p in projects}
    assert {"todo-app", "api-service", "data-pipeline"}.issubset(ids)


def test_list_projects_schema(client: TestClient):
    resp = client.get("/api/projects")
    for p in resp.json():
        assert "id" in p
        assert "name" in p
        assert "path" in p
        assert "language" in p
        assert "description" in p
        assert isinstance(p["tags"], list)
        assert "registered" in p
        assert isinstance(p["is_sample"], bool)


# ── Get project ───────────────────────────────────────────────────────────────

def test_get_project_by_id(client: TestClient):
    resp = client.get("/api/projects/todo-app")
    assert resp.status_code == 200
    p = resp.json()
    assert p["id"] == "todo-app"
    assert p["is_sample"] is True


def test_get_project_not_found(client: TestClient):
    resp = client.get("/api/projects/does-not-exist")
    assert resp.status_code == 404
    assert "detail" in resp.json()


# ── Create project ────────────────────────────────────────────────────────────

def test_create_project_success(client: TestClient, db):
    payload = {
        "name": "My Test Project",
        "path": "/tmp/my-test-project",
        "language": "Python",
        "description": "Created in tests",
        "tags": ["test", "pytest"],
    }
    resp = client.post("/api/projects", json=payload)
    assert resp.status_code == 201
    p = resp.json()
    assert p["id"] == "my-test-project"
    assert p["name"] == "My Test Project"
    assert p["language"] == "Python"
    assert p["is_sample"] is False

    # Cleanup
    client.delete(f"/api/projects/{p['id']}")


def test_create_project_duplicate(client: TestClient):
    # "todo-app" slugifies to "todo-app", which conflicts with the seeded sample
    resp = client.post("/api/projects", json={"name": "todo-app", "path": "/tmp/todo-app"})
    assert resp.status_code == 409


def test_create_project_missing_name(client: TestClient):
    resp = client.post("/api/projects", json={"path": "/tmp/foo"})
    assert resp.status_code == 422


def test_create_project_missing_path(client: TestClient):
    resp = client.post("/api/projects", json={"name": "Foo"})
    assert resp.status_code == 422


def test_create_project_path_traversal_rejected(client: TestClient):
    resp = client.post("/api/projects", json={"name": "Evil Project", "path": "/tmp/../etc/passwd"})
    assert resp.status_code == 422


def test_create_project_blank_name_rejected(client: TestClient):
    resp = client.post("/api/projects", json={"name": "   ", "path": "/tmp/foo"})
    assert resp.status_code == 422


def test_create_project_tags_as_csv_string(client: TestClient, db):
    """Tags may be sent as a comma-separated string."""
    payload = {
        "name": "CSV Tag Project",
        "path": "/tmp/csv-tag",
        "tags": "alpha, beta, gamma",
    }
    resp = client.post("/api/projects", json=payload)
    assert resp.status_code == 201
    p = resp.json()
    assert p["tags"] == ["alpha", "beta", "gamma"]

    client.delete(f"/api/projects/{p['id']}")


# ── Delete project ────────────────────────────────────────────────────────────

def test_delete_project(client: TestClient):
    # Create then delete
    resp = client.post("/api/projects", json={"name": "Temp Delete Project", "path": "/tmp/tdp"})
    assert resp.status_code == 201
    pid = resp.json()["id"]

    del_resp = client.delete(f"/api/projects/{pid}")
    assert del_resp.status_code == 204

    get_resp = client.get(f"/api/projects/{pid}")
    assert get_resp.status_code == 404


def test_delete_project_not_found(client: TestClient):
    resp = client.delete("/api/projects/nonexistent-xyz")
    assert resp.status_code == 404


# ── File tree ─────────────────────────────────────────────────────────────────

def test_tree_sample_fallback(client: TestClient):
    """Sample projects use fixture data when their paths don't exist on disk."""
    resp = client.get("/api/projects/todo-app/tree")
    assert resp.status_code == 200
    body = resp.json()
    assert body["source"] in ("filesystem", "sample")
    tree = body["tree"]
    assert tree["type"] == "dir"
    assert "stats" in body
    stats = body["stats"]
    assert stats["total_files"] >= 0
    assert stats["total_dirs"] >= 0


def test_tree_filesystem_scan(client: TestClient, db):
    """When path exists on disk, source should be 'filesystem'."""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create a small project structure
        p = Path(tmpdir)
        (p / "src").mkdir()
        (p / "src" / "main.py").write_text("print('hello')")
        (p / "README.md").write_text("# Test")
        (p / "requirements.txt").write_text("fastapi\n")

        # Register and scan
        resp = client.post("/api/projects", json={"name": "FS Scan Test", "path": tmpdir})
        assert resp.status_code == 201
        pid = resp.json()["id"]

        tree_resp = client.get(f"/api/projects/{pid}/tree")
        assert tree_resp.status_code == 200
        body = tree_resp.json()
        assert body["source"] == "filesystem"
        assert body["tree"]["type"] == "dir"
        stats = body["stats"]
        assert stats["total_files"] >= 2
        assert stats["total_dirs"] >= 1

        client.delete(f"/api/projects/{pid}")


def test_tree_empty_fallback(client: TestClient):
    """Unknown project paths (no sample fixture) return empty tree."""
    resp = client.post("/api/projects", json={
        "name": "Phantom Project",
        "path": "/nonexistent/path/that/does/not/exist",
    })
    assert resp.status_code == 201
    pid = resp.json()["id"]

    tree_resp = client.get(f"/api/projects/{pid}/tree")
    assert tree_resp.status_code == 200
    body = tree_resp.json()
    assert body["source"] == "empty"
    assert body["tree"]["type"] == "dir"
    assert body["stats"]["total_files"] == 0

    client.delete(f"/api/projects/{pid}")


def test_tree_not_found(client: TestClient):
    resp = client.get("/api/projects/no-such-project/tree")
    assert resp.status_code == 404


# ── Security headers ──────────────────────────────────────────────────────────

def test_security_headers_present(client: TestClient):
    resp = client.get("/api/health")
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "SAMEORIGIN"


# ── OpenAPI docs ──────────────────────────────────────────────────────────────

def test_openapi_schema_accessible(client: TestClient):
    resp = client.get("/api/openapi.json")
    assert resp.status_code == 200
    schema = resp.json()
    assert schema["info"]["title"] == "Project Control Center"
