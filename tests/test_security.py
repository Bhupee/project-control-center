"""Tests for security utilities."""
import pytest
from pathlib import Path
import tempfile
import os

from app.security import is_protected_file, safe_join, mask_secrets, is_safe_path


class TestProtectedFiles:
    def test_env_file(self):
        assert is_protected_file(".env") is True

    def test_env_dotstar(self):
        assert is_protected_file(".env.production") is True
        assert is_protected_file(".env.local") is True

    def test_pem_key(self):
        assert is_protected_file("server.pem") is True
        assert is_protected_file("private.key") is True

    def test_p12_pfx(self):
        assert is_protected_file("cert.p12") is True
        assert is_protected_file("cert.pfx") is True

    def test_id_rsa(self):
        assert is_protected_file("id_rsa") is True
        assert is_protected_file("id_ed25519") is True

    def test_credentials_json(self):
        assert is_protected_file("credentials.json") is True
        assert is_protected_file("service-account.json") is True

    def test_secrets_file(self):
        assert is_protected_file("secrets.yaml") is True
        assert is_protected_file("my_secret_key.txt") is True

    def test_password_file(self):
        assert is_protected_file("db_password.txt") is True

    def test_token_file(self):
        assert is_protected_file("access_token.json") is True

    def test_sqlite_db(self):
        assert is_protected_file("data.sqlite") is True
        assert is_protected_file("app.db") is True

    def test_safe_files(self):
        assert is_protected_file("README.md") is False
        assert is_protected_file("main.py") is False
        assert is_protected_file("requirements.txt") is False
        assert is_protected_file("app.js") is False
        assert is_protected_file("style.css") is False
        assert is_protected_file(".env.example") is False

    def test_case_insensitive(self):
        assert is_protected_file(".ENV") is True
        assert is_protected_file("ID_RSA") is True


class TestSafeJoin:
    def test_safe_path(self, tmp_path):
        result = safe_join(tmp_path, "subdir/file.txt")
        assert result is not None
        assert str(result).startswith(str(tmp_path))

    def test_traversal_blocked(self, tmp_path):
        result = safe_join(tmp_path, "../../etc/passwd")
        assert result is None

    def test_double_dot_blocked(self, tmp_path):
        result = safe_join(tmp_path, "../outside.txt")
        assert result is None

    def test_absolute_path_in_relative_blocked(self, tmp_path):
        # Absolute path passed as relative
        result = safe_join(tmp_path, "/etc/passwd")
        # This resolves to /etc/passwd which is outside tmp_path
        assert result is None

    def test_normal_subdir(self, tmp_path):
        result = safe_join(tmp_path, "a/b/c.py")
        assert result is not None


class TestMaskSecrets:
    def test_password_masked(self):
        result = mask_secrets("password=mysecret123")
        assert "mysecret123" not in result
        assert "[REDACTED]" in result

    def test_token_masked(self):
        result = mask_secrets("token=abc123xyz")
        assert "abc123xyz" not in result
        assert "[REDACTED]" in result

    def test_url_credentials_masked(self):
        result = mask_secrets("https://user:pass@example.com/repo.git")
        assert "pass" not in result
        assert "[REDACTED]" in result

    def test_safe_string_unchanged(self):
        text = "This is a normal log message."
        assert mask_secrets(text) == text

    def test_api_key_masked(self):
        result = mask_secrets("api_key=AKIA1234SECRET")
        assert "AKIA1234SECRET" not in result
        assert "[REDACTED]" in result
