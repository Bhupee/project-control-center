"""Tests for the git status service."""

from pathlib import Path
from unittest.mock import patch

import pytest

from app.services.git_service import (
    ALLOWED_GIT_COMMANDS,
    FORBIDDEN_GIT_COMMANDS,
    _parse_latest_commit,
    _parse_recent_commits,
    _parse_remote_url,
    _parse_status_output,
    _run,
    get_git_status,
    mask_remote_url,
)


@pytest.fixture
def non_git_dir(tmp_path):
    (tmp_path / "README.md").write_text("hello")
    return tmp_path


@pytest.fixture
def git_dir(tmp_path):
    (tmp_path / ".git").mkdir()
    return tmp_path


@pytest.fixture
def missing_dir(tmp_path):
    return tmp_path / "nonexistent"


class TestMaskRemoteUrl:
    def test_masks_user_password_in_https_url(self):
        url = "https://user:secret_token@github.com/org/repo.git"
        masked = mask_remote_url(url)
        assert "secret_token" not in masked
        assert "[REDACTED]" in masked

    def test_masks_token_only_url(self):
        url = "https://ghp_abc123xyz@github.com/org/repo.git"
        masked = mask_remote_url(url)
        assert "ghp_abc123xyz" not in masked
        assert "[REDACTED]" in masked

    def test_leaves_clean_url_unchanged(self):
        url = "https://github.com/org/repo.git"
        assert mask_remote_url(url) == url


class TestStatusParsing:
    def test_clean_status_parser(self):
        output = "## main...origin/main\n"
        parsed = _parse_status_output(output)
        assert parsed["is_clean"] is True
        assert parsed["modified_count"] == 0
        assert parsed["untracked_count"] == 0
        assert parsed["ahead"] == 0
        assert parsed["behind"] == 0

    def test_dirty_status_parser(self):
        output = "## feature\n M src/app.py\n?? new.txt\nMM staged.py\n"
        parsed = _parse_status_output(output)
        assert parsed["is_clean"] is False
        assert parsed["modified_count"] == 2
        assert parsed["untracked_count"] == 1
        assert len(parsed["status_lines"]) == 3

    def test_ahead_behind_parser(self):
        output = "## main...origin/main [ahead 2, behind 1]\n"
        parsed = _parse_status_output(output)
        assert parsed["ahead"] == 2
        assert parsed["behind"] == 1


class TestCommitParsing:
    def test_latest_commit_parsing(self):
        parsed = _parse_latest_commit("abc1234|Initial commit|2026-06-16 12:00:00 +0000")
        assert parsed["latest_hash"] == "abc1234"
        assert parsed["latest_message"] == "Initial commit"
        assert parsed["latest_date"] == "2026-06-16"

    def test_recent_commits_parsing(self):
        output = "\n".join(
            [
                "abc1234 Initial commit",
                "def5678 Add feature",
                "999aaaa Fix bug",
            ]
        )
        commits = _parse_recent_commits(output)
        assert len(commits) == 3
        assert commits[0] == {"hash": "abc1234", "message": "Initial commit"}
        assert commits[1]["hash"] == "def5678"
        assert commits[2]["message"] == "Fix bug"


class TestRemoteParsing:
    def test_remote_url_masking(self):
        output = (
            "origin\thttps://user:secret@github.com/org/repo.git (fetch)\n"
            "origin\thttps://user:secret@github.com/org/repo.git (push)\n"
        )
        url = _parse_remote_url(output)
        assert "secret" not in url
        assert "[REDACTED]" in url


class TestGitStatus:
    def test_non_git_folder(self, non_git_dir):
        result = get_git_status(non_git_dir)
        assert result["is_git_repo"] is False
        assert "Not a git repository" in result["error"]

    def test_missing_path(self, missing_dir):
        result = get_git_status(missing_dir)
        assert result["is_git_repo"] is False
        assert "does not exist" in result["error"]

    def test_result_structure(self, non_git_dir):
        result = get_git_status(non_git_dir)
        for key in (
            "is_git_repo",
            "branch",
            "is_clean",
            "modified_count",
            "untracked_count",
            "ahead",
            "behind",
            "latest_hash",
            "latest_message",
            "latest_date",
            "recent_commits",
            "remote_url",
            "status_lines",
        ):
            assert key in result

    def test_git_unavailable_handled(self, git_dir):
        with patch("app.services.git_service._run", return_value=(-1, "", "git not found")):
            result = get_git_status(git_dir)
            assert result["is_git_repo"] is False
            assert result["error"] == "Git is not available."

    def test_command_timeout_handled(self, git_dir):
        with patch("app.services.git_service._run") as mock_run:
            mock_run.side_effect = [
                (-1, "", "git command timed out"),
            ]
            result = get_git_status(git_dir)
            assert result["error"] == "Git command timed out."

    def test_permission_error_handled(self, git_dir):
        with patch("app.services.git_service._run") as mock_run:
            mock_run.side_effect = [
                (-1, "", "Permission denied"),
            ]
            result = get_git_status(git_dir)
            assert result["error"] == "Permission denied."

    def test_branch_detection(self, git_dir):
        with patch("app.services.git_service._run") as mock_run:
            def side_effect(args, cwd):
                if args == ["branch", "--show-current"]:
                    return (0, "main", "")
                if args == ["status", "--short", "--branch"]:
                    return (0, "## main\n", "")
                if args == ["log", "-1", "--pretty=format:%h|%s|%ci"]:
                    return (0, "abc1234|Initial commit|2026-06-16 12:00:00 +0000", "")
                if args == ["log", "--oneline", "-5"]:
                    return (0, "abc1234 Initial commit", "")
                if args == ["remote", "-v"]:
                    return (0, "origin\thttps://github.com/org/repo.git (fetch)\n", "")
                return (-1, "", "")

            mock_run.side_effect = side_effect
            result = get_git_status(git_dir)
            assert result["is_git_repo"] is True
            assert result["branch"] == "main"
            assert result["is_clean"] is True

    def test_dirty_repo_integration(self, git_dir):
        with patch("app.services.git_service._run") as mock_run:
            def side_effect(args, cwd):
                if args == ["branch", "--show-current"]:
                    return (0, "dev", "")
                if args == ["status", "--short", "--branch"]:
                    return (0, "## dev...origin/dev [ahead 1]\n M file.py\n?? tmp.txt\n", "")
                if args == ["log", "-1", "--pretty=format:%h|%s|%ci"]:
                    return (0, "deadbeef|WIP|2026-06-15 10:00:00 +0000", "")
                if args == ["log", "--oneline", "-5"]:
                    return (0, "deadbeef WIP\ncafe000 Previous", "")
                if args == ["remote", "-v"]:
                    return (0, "origin\tgit@github.com:org/repo.git (fetch)\n", "")
                return (-1, "", "")

            mock_run.side_effect = side_effect
            result = get_git_status(git_dir)
            assert result["is_clean"] is False
            assert result["modified_count"] == 1
            assert result["untracked_count"] == 1
            assert result["ahead"] == 1
            assert result["latest_hash"] == "deadbeef"
            assert len(result["recent_commits"]) == 2

    def test_remote_url_masked(self, git_dir):
        with patch("app.services.git_service._run") as mock_run:
            def side_effect(args, cwd):
                if args == ["branch", "--show-current"]:
                    return (0, "main", "")
                if args == ["status", "--short", "--branch"]:
                    return (0, "## main\n", "")
                if args == ["log", "-1", "--pretty=format:%h|%s|%ci"]:
                    return (0, "abc1234|Initial commit|2026-01-01 00:00:00 +0000", "")
                if args == ["log", "--oneline", "-5"]:
                    return (0, "abc1234 Initial commit", "")
                if args == ["remote", "-v"]:
                    return (
                        0,
                        "origin\thttps://user:secret_token@github.com/org/repo.git (fetch)\n",
                        "",
                    )
                return (-1, "", "")

            mock_run.side_effect = side_effect
            result = get_git_status(git_dir)
            assert "secret_token" not in result["remote_url"]
            assert "[REDACTED]" in result["remote_url"]

    def test_actual_git_repo(self):
        workspace = Path("/workspace")
        if not (workspace / ".git").exists():
            pytest.skip("Not a git repo")
        result = get_git_status(workspace)
        assert result["is_git_repo"] is True
        assert result["branch"] != ""


class TestAllowedCommands:
    def test_forbidden_commands_not_used(self):
        for cmd in FORBIDDEN_GIT_COMMANDS:
            rc, _, stderr = _run([cmd], Path("/workspace"))
            assert rc == -1
            assert "forbidden git command" in stderr

    def test_allowed_commands_only(self):
        assert ("status", "--short", "--branch") in ALLOWED_GIT_COMMANDS
        assert ("branch", "--show-current") in ALLOWED_GIT_COMMANDS
        assert ("log", "-1", "--pretty=format:%h|%s|%ci") in ALLOWED_GIT_COMMANDS
        assert ("log", "--oneline", "-5") in ALLOWED_GIT_COMMANDS
        assert ("remote", "-v") in ALLOWED_GIT_COMMANDS

    def test_rev_parse_is_forbidden(self):
        rc, _, stderr = _run(["rev-parse", "--is-inside-work-tree"], Path("/workspace"))
        assert rc == -1
        assert "forbidden git command" in stderr

    def test_get_url_is_forbidden(self):
        rc, _, stderr = _run(["remote", "get-url", "origin"], Path("/workspace"))
        assert rc == -1
        assert "forbidden git command" in stderr
