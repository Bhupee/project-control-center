"""Tests for security module."""

import pytest

from app.security import is_protected_file, mask_secrets, normalize_relative_path, resolve_safe_path


def test_protected_file_detection():
    assert is_protected_file(".env")
    assert is_protected_file("credentials.json")
    assert is_protected_file("id_rsa")
    assert is_protected_file("my-secret-key.pem")
    assert not is_protected_file("README.md")


def test_path_traversal_blocked():
    with pytest.raises(ValueError, match="traversal"):
        normalize_relative_path("../../etc/passwd")


def test_resolve_safe_path_blocks_escape(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret")
    with pytest.raises(ValueError):
        resolve_safe_path(root, "../outside.txt")


def test_secret_masking():
    text = "https://user:mytoken123@github.com/repo.git"
    masked = mask_secrets(text)
    assert "mytoken123" not in masked
    assert "api_key=***" in mask_secrets("api_key=supersecretvalue")
