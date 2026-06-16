"""Tests for Phase 2: secure file viewer, protected file detection, scanner enhancements.

Coverage:
  - Ignored folders skipped by scanner
  - Protected file detection (patterns.is_protected)
  - Protected file content hidden via API
  - Safe text file preview
  - Markdown preview
  - Binary file blocked
  - Large file blocked
  - Path traversal blocked (../../ etc.)
  - File outside project root blocked
  - Missing file handled
  - Permission error handled (where practical)
  - is_important detection
  - Scanner adds modified / important / protected fields
"""
from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.services.file_viewer import is_binary_content, read_file_safe, resolve_safe_path
from app.services.patterns import is_important, is_protected
from app.services.scanner import compute_tree_stats, scan_tree


# ── Helpers ───────────────────────────────────────────────────────────────────

@pytest.fixture()
def project_dir(client: TestClient, tmp_path: Path):
    """Create a realistic project directory and register it. Yields (project_id, root)."""
    root = tmp_path

    # Safe text files
    (root / "main.py").write_text("def hello():\n    return 'world'\n")
    (root / "README.md").write_text("# Test Project\n\nA **markdown** readme with `code`.\n")
    (root / "requirements.txt").write_text("fastapi\npytest\n")
    (root / "utils.py").write_text("# utilities\n" + "x = 1\n" * 20)

    # Sub-directory
    (root / "src").mkdir()
    (root / "src" / "app.py").write_text("# app\nprint('hello')\n")
    (root / "src" / "config.py").write_text("HOST = 'localhost'\n")

    # Protected files
    (root / ".env").write_text("SECRET_KEY=do_not_show\nDB_PASSWORD=also_secret\n")
    (root / "private.key").write_text("-----BEGIN PRIVATE KEY-----\nfake\n")
    (root / "credentials.json").write_text('{"token": "super_secret"}')

    # Binary file (contains null bytes)
    (root / "binary.bin").write_bytes(b"\x00\x01\x02\x03" + b"hello binary" + b"\xff\xfe")

    # Ignored folder
    (root / "node_modules").mkdir()
    (root / "node_modules" / "dep.js").write_text("ignored")

    # Register project
    resp = client.post("/api/projects", json={
        "name": "File Viewer Test Project",
        "path": str(root),
    })
    assert resp.status_code == 201
    pid = resp.json()["id"]

    yield pid, root

    client.delete(f"/api/projects/{pid}")


# ── patterns.is_protected ─────────────────────────────────────────────────────

class TestIsProtected:
    def test_env_file(self):             assert is_protected(".env") is True
    def test_env_local(self):            assert is_protected(".env.local") is True
    def test_env_production(self):       assert is_protected(".env.production") is True
    def test_pem_cert(self):             assert is_protected("server.pem") is True
    def test_key_file(self):             assert is_protected("private.key") is True
    def test_p12_file(self):             assert is_protected("keystore.p12") is True
    def test_pfx_file(self):             assert is_protected("cert.pfx") is True
    def test_id_rsa(self):               assert is_protected("id_rsa") is True
    def test_id_ed25519(self):           assert is_protected("id_ed25519") is True
    def test_credentials_json(self):     assert is_protected("credentials.json") is True
    def test_service_account(self):      assert is_protected("service-account.json") is True
    def test_service_account_under(self):assert is_protected("service_account.json") is True
    def test_secrets_yaml(self):         assert is_protected("secrets.yaml") is True
    def test_contains_secret(self):      assert is_protected("my_secret_config.py") is True
    def test_contains_password(self):    assert is_protected("db_password.txt") is True
    def test_contains_token(self):       assert is_protected("auth_token.json") is True
    def test_sqlite_db(self):            assert is_protected("projects.sqlite") is True
    def test_db_file(self):              assert is_protected("mydata.db") is True
    def test_case_insensitive(self):     assert is_protected("Server.PEM") is True
    def test_safe_python(self):          assert is_protected("main.py") is False
    def test_safe_readme(self):          assert is_protected("README.md") is False
    def test_safe_requirements(self):    assert is_protected("requirements.txt") is False
    def test_safe_env_example(self):     assert is_protected(".env.example") is False
    def test_safe_generic_json(self):    assert is_protected("config.json") is False


# ── patterns.is_important ─────────────────────────────────────────────────────

class TestIsImportant:
    def test_readme(self):      assert is_important("README.md") is True
    def test_package_json(self): assert is_important("package.json") is True
    def test_requirements(self): assert is_important("requirements.txt") is True
    def test_dockerfile(self):   assert is_important("Dockerfile") is True
    def test_makefile(self):     assert is_important("Makefile") is True
    def test_gitignore(self):    assert is_important(".gitignore") is True
    def test_ordinary_file(self): assert is_important("main.py") is False


# ── is_binary_content ─────────────────────────────────────────────────────────

class TestIsBinaryContent:
    def test_null_byte(self):       assert is_binary_content(b"\x00hello") is True
    def test_plain_text(self):      assert is_binary_content(b"hello world\n") is False
    def test_python_code(self):     assert is_binary_content(b"def foo():\n    pass\n") is False
    def test_empty(self):           assert is_binary_content(b"") is False
    def test_high_non_printable(self): assert is_binary_content(bytes(range(256)) * 10) is True
    def test_utf8_text(self):
        assert is_binary_content("Hello, 世界\n".encode("utf-8")) is False


# ── resolve_safe_path ─────────────────────────────────────────────────────────

class TestResolveSafePath:
    def test_valid_file(self, tmp_path):
        f = tmp_path / "hello.py"
        f.write_text("x")
        result = resolve_safe_path(tmp_path, "hello.py")
        assert result == f.resolve()

    def test_valid_nested(self, tmp_path):
        (tmp_path / "src").mkdir()
        f = tmp_path / "src" / "main.py"
        f.write_text("x")
        result = resolve_safe_path(tmp_path, "src/main.py")
        assert result == f.resolve()

    def test_traversal_dotdot_rejected(self, tmp_path):
        with pytest.raises(ValueError, match="traversal|escapes"):
            resolve_safe_path(tmp_path, "../../etc/passwd")

    def test_traversal_embedded_rejected(self, tmp_path):
        with pytest.raises(ValueError, match="traversal|escapes"):
            resolve_safe_path(tmp_path, "src/../../etc/passwd")

    def test_absolute_path_rejected(self, tmp_path):
        with pytest.raises(ValueError):
            resolve_safe_path(tmp_path, "/etc/passwd")

    def test_empty_path_rejected(self, tmp_path):
        with pytest.raises(ValueError):
            resolve_safe_path(tmp_path, "")

    def test_dot_path_rejected(self, tmp_path):
        with pytest.raises(ValueError):
            resolve_safe_path(tmp_path, ".")

    def test_dotdot_alone_rejected(self, tmp_path):
        with pytest.raises(ValueError):
            resolve_safe_path(tmp_path, "..")


# ── read_file_safe ────────────────────────────────────────────────────────────

class TestReadFileSafe:
    def test_safe_text(self, tmp_path):
        (tmp_path / "hello.py").write_text("print('hi')\n")
        r = read_file_safe(tmp_path, "hello.py")
        assert r["preview_type"] == "text"
        assert r["content"] == "print('hi')\n"
        assert r["line_count"] == 1
        assert r["error"] is None
        assert r["is_protected"] is False

    def test_markdown(self, tmp_path):
        (tmp_path / "README.md").write_text("# Hello\n\nWorld\n")
        r = read_file_safe(tmp_path, "README.md")
        assert r["preview_type"] == "markdown"
        assert r["is_markdown"] is True
        assert r["content"] is not None

    def test_protected_env(self, tmp_path):
        (tmp_path / ".env").write_text("SECRET=top_secret")
        r = read_file_safe(tmp_path, ".env")
        assert r["preview_type"] == "protected"
        assert r["is_protected"] is True
        assert r["content"] is None

    def test_protected_key(self, tmp_path):
        (tmp_path / "private.key").write_text("--- PRIVATE KEY ---")
        r = read_file_safe(tmp_path, "private.key")
        assert r["preview_type"] == "protected"
        assert r["content"] is None

    def test_binary_blocked(self, tmp_path):
        (tmp_path / "data.bin").write_bytes(b"\x00\x01\x02binary")
        r = read_file_safe(tmp_path, "data.bin")
        assert r["preview_type"] == "binary"
        assert r["is_binary"] is True
        assert r["content"] is None

    def test_large_file_blocked(self, tmp_path, monkeypatch):
        (tmp_path / "big.txt").write_bytes(b"x" * 100)
        # Temporarily lower the limit to 50 bytes
        import app.services.file_viewer as fv_mod
        from unittest.mock import patch
        orig = fv_mod.settings.file_max_preview_bytes
        try:
            monkeypatch.setattr(fv_mod.settings, "file_max_preview_bytes", 50)
            r = read_file_safe(tmp_path, "big.txt")
            assert r["preview_type"] == "too_large"
            assert r["content"] is None
        finally:
            monkeypatch.setattr(fv_mod.settings, "file_max_preview_bytes", orig)

    def test_missing_file(self, tmp_path):
        r = read_file_safe(tmp_path, "does_not_exist.py")
        assert r["preview_type"] == "error"
        assert "not found" in r["error"].lower()

    def test_traversal_blocked(self, tmp_path):
        r = read_file_safe(tmp_path, "../../etc/passwd")
        assert r["preview_type"] == "error"
        assert r["content"] is None

    def test_important_flag(self, tmp_path):
        (tmp_path / "README.md").write_text("# hi")
        r = read_file_safe(tmp_path, "README.md")
        assert r["is_important"] is True

    def test_not_important_flag(self, tmp_path):
        (tmp_path / "helper.py").write_text("x = 1")
        r = read_file_safe(tmp_path, "helper.py")
        assert r["is_important"] is False

    @pytest.mark.skipif(os.getuid() == 0, reason="root bypasses permission checks")
    def test_permission_error(self, tmp_path):
        # Use a non-protected name so the permission check is actually reached
        f = tmp_path / "noaccess.txt"
        f.write_text("no access")
        f.chmod(0o000)
        try:
            r = read_file_safe(tmp_path, "noaccess.txt")
            assert r["preview_type"] == "error"
            assert r["content"] is None
        finally:
            f.chmod(0o644)


# ── Scanner: enhanced fields ──────────────────────────────────────────────────

class TestScannerEnhanced:
    def test_file_node_has_modified(self, tmp_path):
        (tmp_path / "app.py").write_text("x = 1")
        result = scan_tree(tmp_path)
        file_node = next(c for c in result["children"] if c["name"] == "app.py")
        assert "modified" in file_node
        assert isinstance(file_node["modified"], float)

    def test_file_node_has_important(self, tmp_path):
        (tmp_path / "README.md").write_text("# hi")
        (tmp_path / "app.py").write_text("x = 1")
        result = scan_tree(tmp_path)
        readme = next(c for c in result["children"] if c["name"] == "README.md")
        app    = next(c for c in result["children"] if c["name"] == "app.py")
        assert readme["important"] is True
        assert app["important"] is False

    def test_file_node_has_protected(self, tmp_path):
        (tmp_path / ".env").write_text("SECRET=x")
        (tmp_path / "app.py").write_text("x = 1")
        result = scan_tree(tmp_path)
        # .env starts with "." so it's excluded by the dotfile filter
        # Use a non-dotfile protected name instead
        (tmp_path / "private.key").write_text("key")
        result = scan_tree(tmp_path)
        key_node = next((c for c in result["children"] if c["name"] == "private.key"), None)
        assert key_node is not None
        assert key_node["protected"] is True

    def test_non_protected_file_flag(self, tmp_path):
        (tmp_path / "main.py").write_text("x = 1")
        result = scan_tree(tmp_path)
        node = next(c for c in result["children"] if c["name"] == "main.py")
        assert node["protected"] is False

    def test_ignored_folders_skipped(self, tmp_path):
        for folder in ["node_modules", ".git", "__pycache__", ".venv", "dist", "build",
                       ".next", "coverage", ".pio", ".gradle", ".idea", ".vscode",
                       "target", "vendor"]:
            (tmp_path / folder).mkdir()
            (tmp_path / folder / "file.txt").write_text("ignore me")
        (tmp_path / "main.py").write_text("real file")
        result = scan_tree(tmp_path)
        child_names = {c["name"] for c in result["children"]}
        for folder in ["node_modules", ".git", "__pycache__", ".venv", "dist", "build",
                       ".next", "coverage", "vendor"]:
            assert folder not in child_names, f"{folder!r} should be ignored"
        assert "main.py" in child_names

    def test_dir_node_has_modified(self, tmp_path):
        (tmp_path / "subdir").mkdir()
        (tmp_path / "subdir" / "f.py").write_text("x")
        result = scan_tree(tmp_path)
        subdir = next(c for c in result["children"] if c["name"] == "subdir")
        assert "modified" in subdir
        assert isinstance(subdir["modified"], float)


# ── API: GET /api/projects/{id}/file ─────────────────────────────────────────

class TestFileViewerAPI:
    def test_safe_text_file(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=main.py")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "text"
        assert body["content"] is not None
        assert "hello" in body["content"]

    def test_markdown_file(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=README.md")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "markdown"
        assert body["is_markdown"] is True
        assert body["content"] is not None

    def test_nested_file(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=src/app.py")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "text"
        assert body["name"] == "app.py"

    def test_protected_env_hidden(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=.env")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "protected"
        assert body["is_protected"] is True
        assert body["content"] is None
        assert "SECRET" not in str(body)

    def test_protected_key_hidden(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=private.key")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "protected"
        assert body["content"] is None

    def test_binary_blocked(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=binary.bin")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "binary"
        assert body["is_binary"] is True
        assert body["content"] is None

    def test_path_traversal_blocked(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=../../etc/passwd")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "error"
        assert body["content"] is None

    def test_absolute_path_blocked(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=/etc/passwd")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "error"
        assert body["content"] is None

    def test_missing_file(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=nonexistent.py")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "error"
        assert body["content"] is None

    def test_project_not_found(self, client):
        resp = client.get("/api/projects/no-such-project/file?path=main.py")
        assert resp.status_code == 404

    def test_sample_project_returns_404(self, client):
        # Sample projects have paths that don't exist on disk
        resp = client.get("/api/projects/todo-app/file?path=main.py")
        assert resp.status_code == 404

    def test_important_file_flagged(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=README.md")
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_important"] is True

    def test_ordinary_file_not_flagged(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/file?path=main.py")
        assert resp.status_code == 200
        body = resp.json()
        assert body["is_important"] is False

    def test_large_file_preview_blocked(self, client, project_dir, monkeypatch):
        pid, root = project_dir
        # Write a file just above a tiny limit
        (root / "big.txt").write_bytes(b"A" * 200)
        import app.services.file_viewer as fv
        monkeypatch.setattr(fv.settings, "file_max_preview_bytes", 100)
        resp = client.get(f"/api/projects/{pid}/file?path=big.txt")
        assert resp.status_code == 200
        body = resp.json()
        assert body["preview_type"] == "too_large"
        assert body["content"] is None


# ── Enhanced tree endpoint ────────────────────────────────────────────────────

class TestEnhancedTreeAPI:
    def test_tree_has_modified_field(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/tree")
        assert resp.status_code == 200
        body = resp.json()
        assert body["source"] == "filesystem"
        # Walk tree looking for a file with a modified timestamp
        def find_files(node):
            if node["type"] == "file":
                yield node
            for c in node.get("children") or []:
                yield from find_files(c)
        files = list(find_files(body["tree"]))
        assert any(f.get("modified") is not None for f in files)

    def test_tree_has_important_field(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/tree")
        body = resp.json()
        def find_by_name(node, name):
            if node["name"] == name:
                return node
            for c in node.get("children") or []:
                n = find_by_name(c, name)
                if n: return n
            return None
        readme = find_by_name(body["tree"], "README.md")
        assert readme is not None
        assert readme["important"] is True

    def test_tree_has_protected_field(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/tree")
        body = resp.json()
        def find_by_name(node, name):
            if node["name"] == name:
                return node
            for c in node.get("children") or []:
                n = find_by_name(c, name)
                if n: return n
            return None
        key_node = find_by_name(body["tree"], "private.key")
        assert key_node is not None
        assert key_node["protected"] is True

    def test_node_modules_excluded(self, client, project_dir):
        pid, root = project_dir
        resp = client.get(f"/api/projects/{pid}/tree")
        body = resp.json()
        def find_by_name(node, name):
            if node["name"] == name:
                return node
            for c in node.get("children") or []:
                n = find_by_name(c, name)
                if n: return n
            return None
        nm = find_by_name(body["tree"], "node_modules")
        assert nm is None
