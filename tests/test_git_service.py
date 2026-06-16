"""Tests for git service."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from app.services.git_service import get_git_status, _parse_status_branch


def test_non_git_folder_handled():
    with tempfile.TemporaryDirectory() as tmp:
        result = get_git_status(tmp)
        assert not result["is_git_repo"]


def test_branch_status_parser():
    branch, ahead, behind = _parse_status_branch("## main...origin/main [ahead 2, behind 1]")
    assert branch == "main"
    assert ahead == 2
    assert behind == 1


def test_git_unavailable_mocked():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / ".git").mkdir()
        with patch("app.services.git_service._run_git", return_value=(-1, "", "Git is not available")):
            result = get_git_status(tmp)
            assert result["is_git_repo"]
            assert result["error"] is not None


def test_remote_url_token_masked():
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / ".git").mkdir()
        status_out = "## main\n"
        remote_out = "origin\thttps://user:ghp_secret1234567890abcdef@github.com/repo.git (fetch)\n"

        def mock_git(cwd, args):
            if "status" in args:
                return 0, status_out, ""
            if "remote" in args:
                return 0, remote_out, ""
            if "branch" in args:
                return 0, "main", ""
            if "log" in args and "-1" in args:
                return 0, "abc123|msg|2026-01-01", ""
            if "log" in args:
                return 0, "abc123 init", ""
            return 0, "", ""

        with patch("app.services.git_service._run_git", side_effect=mock_git):
            result = get_git_status(tmp)
            assert result["remote_origin"] is not None
            assert "ghp_secret" not in result["remote_origin"]
