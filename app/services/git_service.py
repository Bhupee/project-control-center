"""Safe read-only Git status service."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from app.security import mask_secrets

ALLOWED_COMMANDS = {
    "status": ["git", "status", "--short", "--branch"],
    "branch": ["git", "branch", "--show-current"],
    "log1": ["git", "log", "-1", "--pretty=format:%H|%s|%ci"],
    "log5": ["git", "log", "--oneline", "-5"],
    "remote": ["git", "remote", "-v"],
}

GIT_TIMEOUT = 10


def _run_git(cwd: Path, args: list[str]) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            args,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=GIT_TIMEOUT,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except subprocess.TimeoutExpired:
        return -1, "", "Git command timed out"
    except FileNotFoundError:
        return -1, "", "Git is not available"
    except OSError as exc:
        return -1, "", str(exc)


def _is_git_repo(path: Path) -> bool:
    return (path / ".git").exists()


def _parse_status_branch(line: str) -> tuple[str | None, int, int]:
    """Parse ## branch...origin/branch [ahead N, behind M]."""
    branch = None
    ahead = behind = 0
    m = re.match(r"## ([^\s.]+)(?:\.\.\.[^\s\[]+)?(?: \[ahead (\d+))?(?:, behind (\d+))?\]?", line)
    if m:
        branch = m.group(1)
        if m.group(2):
            ahead = int(m.group(2))
        if m.group(3):
            behind = int(m.group(3))
    return branch, ahead, behind


def get_git_status(project_path: str) -> dict[str, Any]:
    """Return read-only Git status for a project folder."""
    root = Path(project_path)
    empty: dict[str, Any] = {
        "is_git_repo": False,
        "branch": None,
        "is_clean": True,
        "modified_count": 0,
        "untracked_count": 0,
        "ahead": 0,
        "behind": 0,
        "latest_commit_hash": None,
        "latest_commit_message": None,
        "latest_commit_date": None,
        "recent_commits": [],
        "remote_origin": None,
        "error": None,
    }

    if not root.exists():
        empty["error"] = "Path does not exist"
        return empty

    if not _is_git_repo(root):
        return empty

    result = {**empty, "is_git_repo": True}

    code, stdout, stderr = _run_git(root, ALLOWED_COMMANDS["status"])
    if code != 0:
        result["error"] = stderr or "git status failed"
        return result

    lines = stdout.splitlines()
    branch = None
    ahead = behind = 0
    modified = untracked = 0

    for line in lines:
        if line.startswith("## "):
            branch, ahead, behind = _parse_status_branch(line)
        elif line.startswith("??"):
            untracked += 1
        elif line.strip():
            modified += 1

    result["branch"] = branch
    result["ahead"] = ahead
    result["behind"] = behind
    result["modified_count"] = modified
    result["untracked_count"] = untracked
    result["is_clean"] = modified == 0 and untracked == 0

    code, stdout, _ = _run_git(root, ALLOWED_COMMANDS["branch"])
    if code == 0 and stdout:
        result["branch"] = stdout

    code, stdout, _ = _run_git(root, ALLOWED_COMMANDS["log1"])
    if code == 0 and stdout and "|" in stdout:
        parts = stdout.split("|", 2)
        result["latest_commit_hash"] = parts[0][:7]
        result["latest_commit_message"] = mask_secrets(parts[1])
        result["latest_commit_date"] = parts[2] if len(parts) > 2 else None

    code, stdout, _ = _run_git(root, ALLOWED_COMMANDS["log5"])
    if code == 0 and stdout:
        commits = []
        for line in stdout.splitlines():
            parts = line.split(" ", 1)
            if len(parts) == 2:
                commits.append({"hash": parts[0][:7], "message": mask_secrets(parts[1])})
        result["recent_commits"] = commits

    code, stdout, _ = _run_git(root, ALLOWED_COMMANDS["remote"])
    if code == 0 and stdout:
        for line in stdout.splitlines():
            if "origin" in line and "(fetch)" in line:
                url = line.split()[1]
                result["remote_origin"] = mask_secrets(url)
                break

    return result
