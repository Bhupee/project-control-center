"""Tests for Phase 7 file tree scanner and routes."""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

from app.config import LARGE_FILE_THRESHOLD_BYTES
from app.services.file_utils import is_protected_file
from app.services.scanner_service import build_file_tree


@pytest.fixture
def tree_project(tmp_path) -> Path:
    root = tmp_path / "project"
    src = root / "src"
    src.mkdir(parents=True)
    (root / "README.md").write_text("# Demo\n")
    (root / "requirements.txt").write_text("flask\n")
    (root / "large.bin").write_bytes(b"x" * (LARGE_FILE_THRESHOLD_BYTES + 1))
    (root / ".env").write_text("SECRET=1\n")
    (root / "secrets.yaml").write_text("key: value\n")

    ignored = root / "node_modules" / "hidden.js"
    ignored.parent.mkdir()
    ignored.write_text("// skipped\n")

    return root


def _find_node(node: dict, name: str) -> dict | None:
    if node.get("name") == name:
        return node
    for child in node.get("children") or []:
        found = _find_node(child, name)
        if found:
            return found
    return None


def test_build_file_tree_structure(tree_project):
    result = build_file_tree(tree_project)
    assert result["path_exists"] is True
    assert result["path_status"] == "accessible"
    tree = result["tree"]
    assert tree["type"] == "directory"
    readme = _find_node(tree, "README.md")
    assert readme is not None
    assert readme["type"] == "file"
    assert readme["important"] is True
    assert readme["relative_path"] == "README.md"


def test_ignored_folders_skipped(tree_project):
    result = build_file_tree(tree_project)
    assert _find_node(result["tree"], "node_modules") is None
    assert _find_node(result["tree"], "hidden.js") is None


def test_protected_files_marked(tree_project):
    result = build_file_tree(tree_project)
    env_node = _find_node(result["tree"], ".env")
    assert env_node is not None
    assert env_node["protected"] is True
    assert is_protected_file(tree_project / ".env")


def test_important_files_marked(tree_project):
    result = build_file_tree(tree_project)
    req = _find_node(result["tree"], "requirements.txt")
    assert req is not None
    assert req["important"] is True


def test_large_files_marked(tree_project):
    result = build_file_tree(tree_project)
    large = _find_node(result["tree"], "large.bin")
    assert large is not None
    assert large["large"] is True
    assert result["stats"]["large_count"] >= 1


def test_missing_path_handled(tmp_path):
    result = build_file_tree(tmp_path / "missing")
    assert result["path_exists"] is False
    assert result["path_status"] == "missing"
    assert result["tree"] is None


def test_unsafe_symlink_handled(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("outside")
    link = root / "escape-link"
    link.symlink_to(outside)
    result = build_file_tree(root)
    node = _find_node(result["tree"], "escape-link")
    assert node is not None
    assert node["symlink"] is True
    assert node["symlink_unsafe"] is True


def test_tree_route_renders(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/tree")
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "File Tree" in body
    assert "README" in body or "src" in body


def test_tree_route_missing_path(client, app, sample_project_path):
    from app.registry import create_project

    project = create_project(
        name="Missing Tree",
        path="/nonexistent/tree/path",
        project_type="General",
    )
    response = client.get(f"/projects/{project['id']}/tree")
    assert response.status_code == 200
    assert "does not exist" in response.get_data(as_text=True)


def test_tree_page_no_forbidden_buttons(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/tree")
    body = response.get_data(as_text=True).lower()
    for label in ("delete", "remove", "rename", "download", "edit file", "save file"):
        assert label not in body


def test_tree_previewable_links(client, sample_project):
    response = client.get(f"/projects/{sample_project['id']}/tree")
    body = response.get_data(as_text=True)
    assert "tree-file-link" in body
    assert "/file?" in body


@pytest.mark.skipif(os.name == "nt", reason="chmod not reliable on Windows")
def test_permission_error_handled(tmp_path):
    root = tmp_path / "project"
    restricted = root / "restricted"
    restricted.mkdir(parents=True)
    (restricted / "visible.txt").write_text("ok")
    if os.geteuid() == 0:
        pytest.skip("root can read all directories")
    restricted.chmod(0)
    try:
        result = build_file_tree(root)
        node = _find_node(result["tree"], "restricted")
        assert node is not None
        assert node.get("error") == "permission denied"
    finally:
        restricted.chmod(stat.S_IRWXU)
