"""Tests for the git status service."""
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

from app.services.git_service import get_git_status


@pytest.fixture
def non_git_dir(tmp_path):
    (tmp_path / "README.md").write_text("hello")
    return tmp_path


@pytest.fixture
def missing_dir(tmp_path):
    return tmp_path / "nonexistent"


class TestGitStatus:
    def test_non_git_folder(self, non_git_dir):
        result = get_git_status(non_git_dir)
        assert result["is_git_repo"] is False
        assert result["error"] != ""

    def test_missing_path(self, missing_dir):
        result = get_git_status(missing_dir)
        assert result["is_git_repo"] is False
        assert "does not exist" in result["error"]

    def test_result_structure(self, non_git_dir):
        result = get_git_status(non_git_dir)
        assert "is_git_repo" in result
        assert "branch" in result
        assert "is_clean" in result
        assert "modified_count" in result
        assert "untracked_count" in result
        assert "ahead" in result
        assert "behind" in result
        assert "latest_hash" in result
        assert "latest_message" in result
        assert "recent_commits" in result
        assert "remote_url" in result
        assert "status_lines" in result

    def test_git_unavailable_handled(self, non_git_dir):
        """Simulate git not being installed."""
        with patch("app.services.git_service._run", return_value=(-1, "", "git not found")):
            result = get_git_status(non_git_dir)
            assert result["is_git_repo"] is False

    def test_remote_url_masked(self, tmp_path):
        """Remote URL with credentials should be masked."""
        with patch("app.services.git_service._run") as mock_run:
            def side_effect(args, cwd):
                if args == ["rev-parse", "--is-inside-work-tree"]:
                    return (0, "true", "")
                if args == ["branch", "--show-current"]:
                    return (0, "main", "")
                if args[0] == "status":
                    return (0, "## main\n", "")
                if args[0] == "log" and args[1] == "-1":
                    return (0, "abc1234|Initial commit|2026-01-01", "")
                if args[0] == "log" and args[1] == "--oneline":
                    return (0, "abc1234|Initial commit|Dev|2026-01-01", "")
                if "get-url" in args:
                    return (0, "https://user:secret_token@github.com/org/repo.git", "")
                return (-1, "", "")

            mock_run.side_effect = side_effect
            result = get_git_status(tmp_path)
            assert "secret_token" not in result["remote_url"]
            assert "[REDACTED]" in result["remote_url"]

    def test_actual_git_repo(self, tmp_path):
        """Test with the workspace's own git repo."""
        import subprocess
        workspace = Path("/workspace")
        if not (workspace / ".git").exists():
            pytest.skip("Not a git repo")
        result = get_git_status(workspace)
        assert result["is_git_repo"] is True
        assert result["branch"] != ""
