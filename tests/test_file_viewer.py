"""Tests for Phase 8 secure read-only file viewer."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import MAX_FILE_VIEWER_BYTES
from app.services.file_service import build_file_preview
from app.services.scanner_service import build_file_tree
from app.services.security import resolve_safe_project_file


@pytest.fixture
def viewer_project(tmp_path) -> Path:
    root = tmp_path / "project"
    src = root / "src"
    src.mkdir(parents=True)
    (root / "README.md").write_text("# Title\n\nSome **markdown** content.\n")
    (root / "notes.txt").write_text("line one\nline two\n")
    (root / "settings.py").write_text('api_key="secret123456789"\n')
    (root / ".env").write_text("PASSWORD=hidden\n")
    (root / "bad.py").write_bytes(b"print('\x00')\n")
    (root / "large.txt").write_text("x" * (MAX_FILE_VIEWER_BYTES + 1))
    (root / "subdir").mkdir()
    (root / "subdir" / "nested.py").write_text("print('ok')\n")
    return root


FORBIDDEN_VIEWER_LABELS = (
    "edit file",
    "save file",
    "delete file",
    "rename file",
    "move file",
    "upload",
    "download file",
    "open terminal",
    "run command",
)


def _assert_no_forbidden_viewer_buttons(body: str) -> None:
    lower = body.lower()
    for label in FORBIDDEN_VIEWER_LABELS:
        assert label not in lower
    for tag in (">edit<", ">save<", ">delete<", ">rename<", ">move<", ">upload<", ">download<"):
        assert tag not in lower


def test_file_viewer_route_safe_text(client, sample_project):
    response = client.get(
        f"/projects/{sample_project['id']}/file",
        query_string={"path": "src/app.py"},
    )
    assert response.status_code == 200
    body = response.get_data(as_text=True)
    assert "File Viewer" in body
    assert "TODO" in body
    assert "line-number" in body
    _assert_no_forbidden_viewer_buttons(body)


def test_markdown_preview_works(client, sample_project, sample_project_path):
    readme = sample_project_path / "README.md"
    readme.write_text("# Demo\n\nHello **world**.\n")
    response = client.get(
        f"/projects/{sample_project['id']}/file",
        query_string={"path": "README.md"},
    )
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Rendered preview" in body
    assert "Raw markdown" in body
    assert "<h1>Demo</h1>" in body
    readme.unlink(missing_ok=True)


def test_line_numbers_shown(client, sample_project):
    response = client.get(
        f"/projects/{sample_project['id']}/file",
        query_string={"path": "src/app.py"},
    )
    body = response.get_data(as_text=True)
    assert 'class="line-number"' in body
    assert ">1<" in body or "line-number" in body


def test_protected_file_blocked(client, sample_project, sample_project_path):
    env_path = sample_project_path / ".env"
    env_path.write_text("SECRET=1\n")
    response = client.get(
        f"/projects/{sample_project['id']}/file",
        query_string={"path": ".env"},
    )
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "Protected file" in body
    assert "SECRET=1" not in body
    env_path.unlink(missing_ok=True)


def test_binary_file_blocked(viewer_project):
    preview = build_file_preview(viewer_project, "bad.py")
    assert preview["blocked"] is True
    assert "Binary" in preview["error"]


def test_large_file_blocked(viewer_project):
    preview = build_file_preview(viewer_project, "large.txt")
    assert preview["blocked"] is True
    assert "maximum preview size" in preview["error"].lower()


def test_directory_blocked(viewer_project):
    preview = build_file_preview(viewer_project, "subdir")
    assert preview["blocked"] is True
    assert "Directories" in preview["error"]


def test_missing_file_handled(viewer_project):
    preview = build_file_preview(viewer_project, "missing.py")
    assert preview["blocked"] is True
    assert "not found" in preview["error"].lower()


def test_path_traversal_blocked(viewer_project):
    with pytest.raises(ValueError, match="traversal"):
        resolve_safe_project_file(viewer_project, "../../etc/passwd")


def test_absolute_path_blocked(viewer_project):
    with pytest.raises(ValueError, match="Absolute"):
        resolve_safe_project_file(viewer_project, "/etc/passwd")


def test_unsafe_symlink_blocked(viewer_project, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("outside")
    link = viewer_project / "escape.txt"
    link.symlink_to(outside)
    preview = build_file_preview(viewer_project, "escape.txt")
    assert preview["blocked"] is True
    assert "Symlink" in preview["error"] or "outside" in preview["error"].lower()


def test_secret_masking_in_preview(viewer_project):
    preview = build_file_preview(viewer_project, "settings.py")
    assert preview["blocked"] is False
    combined = "\n".join(line["text"] for line in preview["lines"])
    assert "secret123456789" not in combined
    assert "api_key=***" in combined or "***" in combined


def test_build_file_preview_text_file(viewer_project):
    preview = build_file_preview(viewer_project, "notes.txt")
    assert preview["blocked"] is False
    assert preview["line_count"] == 2
    assert preview["lines"][0]["number"] == 1
    assert preview["lines"][0]["text"] == "line one"


def test_tree_links_only_previewable_files(client, sample_project, sample_project_path):
    env_path = sample_project_path / ".env"
    env_path.write_text("X=1\n")
    dat_path = sample_project_path / "src/binary.dat"
    dat_path.write_bytes(b"\x00\x01")

    response = client.get(f"/projects/{sample_project['id']}/tree")
    body = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "tree-file-link" in body
    assert "/file?path=src%2Fapp.py" in body or "path=src/app.py" in body
    assert ".env" in body
    assert "/file?path=.env" not in body
    assert "path=.env" not in body.replace("%2F", "/")
    env_path.unlink(missing_ok=True)


def test_tree_previewable_flag(viewer_project):
    result = build_file_tree(viewer_project)
    tree = result["tree"]

    def find(name: str) -> dict | None:
        def walk(node: dict) -> dict | None:
            if node.get("name") == name:
                return node
            for child in node.get("children") or []:
                found = walk(child)
                if found:
                    return found
            return None

        return walk(tree)

    assert find("notes.txt")["previewable"] is True
    assert find(".env")["previewable"] is False
    assert find("bad.py")["previewable"] is True
    assert find("large.txt")["previewable"] is False


def test_viewer_no_forbidden_buttons(client, sample_project):
    response = client.get(
        f"/projects/{sample_project['id']}/file",
        query_string={"path": "src/app.py"},
    )
    _assert_no_forbidden_viewer_buttons(response.get_data(as_text=True))


def test_viewer_back_to_tree_link(client, sample_project):
    response = client.get(
        f"/projects/{sample_project['id']}/file",
        query_string={"path": "src/app.py"},
    )
    body = response.get_data(as_text=True)
    assert "Back to tree" in body
    assert f"/projects/{sample_project['id']}/tree" in body


def test_viewer_copy_path_button(client, sample_project):
    response = client.get(
        f"/projects/{sample_project['id']}/file",
        query_string={"path": "src/app.py"},
    )
    body = response.get_data(as_text=True)
    assert "Copy relative path" in body
    assert 'data-path="src/app.py"' in body


def test_viewer_route_not_found(client):
    response = client.get("/projects/unknown-id/file", query_string={"path": "a.txt"})
    assert response.status_code == 404
