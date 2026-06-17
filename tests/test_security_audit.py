"""Phase 10 security audit and release-readiness tests."""

from __future__ import annotations

import pytest

from app import create_app
from app.config import MINDMAP_EXPORT_DIR
from app.services.git_service import FORBIDDEN_GIT_COMMANDS, _run
from app.services.mindmap_service import export_mindmap_to_file, generate_mindmap_for_project
from app.services.security import resolve_safe_project_file

FORBIDDEN_UI_PHRASES = (
    "delete project",
    "remove project",
    "rename project",
    "move project",
    "edit file",
    "delete file",
    "save file",
    "upload file",
    ">delete<",
    ">rename<",
    ">remove<",
)


def _assert_no_forbidden_ui(body: str) -> None:
    lower = body.lower()
    for phrase in FORBIDDEN_UI_PHRASES:
        assert phrase not in lower


def test_documented_routes_registered():
    app = create_app({"TESTING": True, "SKIP_BOOTSTRAP": True})
    rules = {rule.rule for rule in app.url_map.iter_rules() if rule.endpoint != "static"}
    expected = {
        "/",
        "/projects/add",
        "/projects/<project_id>/manage",
        "/projects/<project_id>",
        "/projects/<project_id>/git",
        "/projects/<project_id>/summary",
        "/projects/<project_id>/tree",
        "/projects/<project_id>/file",
        "/projects/<project_id>/mindmap",
        "/projects/<project_id>/mindmap/export",
        "/projects/<project_id>/tasks",
        "/tasks",
        "/search",
        "/projects/<project_id>/search",
    }
    assert expected.issubset(rules)


@pytest.mark.parametrize(
    "path",
    ("/", "/tasks", "/search?q=test", "/projects/add"),
)
def test_read_only_pages_lack_forbidden_actions(client, path):
    response = client.get(path)
    assert response.status_code == 200
    _assert_no_forbidden_ui(response.get_data(as_text=True))


def test_project_pages_lack_forbidden_actions(client, sample_project):
    pid = sample_project["id"]
    pages = (
        f"/projects/{pid}",
        f"/projects/{pid}/git",
        f"/projects/{pid}/summary",
        f"/projects/{pid}/tree",
        f"/projects/{pid}/file?path=src/app.py",
        f"/projects/{pid}/mindmap",
        f"/projects/{pid}/tasks",
        f"/projects/{pid}/search?q=TODO",
        f"/projects/{pid}/manage",
    )
    for url in pages:
        response = client.get(url)
        assert response.status_code == 200, url
        _assert_no_forbidden_ui(response.get_data(as_text=True))


def test_mindmap_export_dir_under_data_exports():
    resolved = MINDMAP_EXPORT_DIR.resolve()
    assert resolved.name == "mindmaps"
    assert resolved.parent.name == "exports"
    assert resolved.parent.parent.name == "data"


def test_export_writes_only_to_exports_dir(sample_project, tmp_path):
    export_dir = tmp_path / "exports" / "mindmaps"
    source = generate_mindmap_for_project(sample_project)["source"]
    path = export_mindmap_to_file(sample_project, source, export_dir=export_dir)
    assert path.parent.resolve() == export_dir.resolve()
    assert path.suffix == ".mmd"


def test_git_write_commands_forbidden(tmp_path):
    for cmd in FORBIDDEN_GIT_COMMANDS:
        rc, _, stderr = _run([cmd], tmp_path)
        assert rc == -1
        assert "forbidden" in stderr.lower()


def test_path_traversal_blocked_in_file_resolver(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    with pytest.raises(ValueError):
        resolve_safe_project_file(root, "../../etc/passwd")
    with pytest.raises(ValueError):
        resolve_safe_project_file(root, "/etc/passwd")


def test_unsafe_symlink_blocked_in_preview(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("outside")
    (root / "link.txt").symlink_to(outside)
    from app.services.file_service import build_file_preview

    preview = build_file_preview(root, "link.txt")
    assert preview["blocked"] is True


def test_protected_file_not_previewed(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / ".env").write_text("password=top_secret_value\n")
    from app.services.file_service import build_file_preview

    preview = build_file_preview(root, ".env")
    assert preview["blocked"] is True
    assert "top_secret_value" not in preview.get("error", "")


def test_secrets_masked_in_search():
    from app.services.security import mask_secrets

    assert "mytoken123456" not in mask_secrets("token: mytoken123456789")


def test_legacy_node_not_required_for_flask_app():
    """Flask factory registers routes without Node."""
    app = create_app({"TESTING": True, "SKIP_BOOTSTRAP": True})
    assert any(rule.rule == "/" for rule in app.url_map.iter_rules())
