"""Git status service — safe, read-only git queries."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

_GIT_TIMEOUT = 10  # seconds

FORBIDDEN_GIT_COMMANDS = frozenset(
    {
        "pull",
        "push",
        "commit",
        "reset",
        "clean",
        "checkout",
        "merge",
        "rebase",
        "stash",
    }
)

ALLOWED_GIT_COMMANDS = frozenset(
    {
        ("status", "--short", "--branch"),
        ("branch", "--show-current"),
        ("log", "-1", "--pretty=format:%h|%s|%ci"),
        ("log", "--oneline", "-5"),
        ("remote", "-v"),
    }
)

_URL_CREDENTIALS_RE = re.compile(
    r"(https?://)([^:@\s/]+:[^@\s/]+@)",
    re.IGNORECASE,
)
_TOKEN_IN_URL_RE = re.compile(
    r"(https?://)([^@\s/]+)@",
    re.IGNORECASE,
)


def mask_remote_url(url: str) -> str:
    """Mask credentials and tokens in remote URLs."""
    if not url:
        return url
    masked = _URL_CREDENTIALS_RE.sub(r"\1[REDACTED]@", url)
    masked = _TOKEN_IN_URL_RE.sub(r"\1[REDACTED]@", masked)
    return masked


def _is_allowed_git_args(args: tuple[str, ...]) -> bool:
    if not args:
        return False
    if args[0] in FORBIDDEN_GIT_COMMANDS:
        return False
    if args in ALLOWED_GIT_COMMANDS:
        return True
    return False


def _run(args: list[str], cwd: Path) -> tuple[int, str, str]:
    """Run an allowed git sub-command and return (returncode, stdout, stderr)."""
    if not _is_allowed_git_args(tuple(args)):
        return -1, "", f"forbidden git command: {' '.join(args)}"

    try:
        proc = subprocess.run(
            ["git"] + args,
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=_GIT_TIMEOUT,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return -1, "", "git not found"
    except subprocess.TimeoutExpired:
        return -1, "", "git command timed out"
    except (PermissionError, OSError) as exc:
        return -1, "", str(exc)


def _is_git_repository(project_path: Path) -> bool:
    git_path = project_path / ".git"
    return git_path.exists()


def _parse_status_output(status_out: str) -> dict[str, Any]:
    lines = status_out.splitlines()
    branch_line = lines[0] if lines else ""

    ahead = 0
    behind = 0
    ahead_match = re.search(r"ahead (\d+)", branch_line)
    behind_match = re.search(r"behind (\d+)", branch_line)
    if ahead_match:
        ahead = int(ahead_match.group(1))
    if behind_match:
        behind = int(behind_match.group(1))

    modified_count = 0
    untracked_count = 0
    status_lines: list[dict[str, str]] = []

    for line in lines[1:]:
        if len(line) < 3:
            continue
        code = line[:2]
        filename = line[3:].strip()
        if code.strip() == "??":
            untracked_count += 1
            status_lines.append({"state": "?", "file": filename})
        elif code.strip():
            modified_count += 1
            status_lines.append({"state": code.strip(), "file": filename})

    return {
        "ahead": ahead,
        "behind": behind,
        "modified_count": modified_count,
        "untracked_count": untracked_count,
        "status_lines": status_lines,
        "is_clean": modified_count == 0 and untracked_count == 0,
    }


def _parse_latest_commit(log_out: str) -> dict[str, str]:
    parts = log_out.split("|", 2)
    if len(parts) != 3:
        return {"latest_hash": "", "latest_message": "", "latest_date": ""}
    return {
        "latest_hash": parts[0],
        "latest_message": parts[1],
        "latest_date": parts[2][:10],
    }


def _parse_recent_commits(commits_out: str) -> list[dict[str, str]]:
    commits: list[dict[str, str]] = []
    for line in commits_out.splitlines():
        line = line.strip()
        if not line:
            continue
        space_idx = line.find(" ")
        if space_idx == -1:
            commits.append({"hash": line, "message": ""})
        else:
            commits.append(
                {
                    "hash": line[:space_idx],
                    "message": line[space_idx + 1 :].strip(),
                }
            )
    return commits


def _parse_remote_url(remote_out: str) -> str:
    for line in remote_out.splitlines():
        match = re.match(r"origin\s+(\S+)\s+\(fetch\)", line)
        if match:
            return mask_remote_url(match.group(1))
    return ""


def get_git_status(project_path: Path) -> dict[str, Any]:
    """Return a safe git status snapshot for *project_path*."""
    result: dict[str, Any] = {
        "is_git_repo": False,
        "branch": "",
        "is_clean": True,
        "modified_count": 0,
        "untracked_count": 0,
        "ahead": 0,
        "behind": 0,
        "latest_hash": "",
        "latest_message": "",
        "latest_date": "",
        "recent_commits": [],
        "remote_url": "",
        "status_lines": [],
        "error": "",
    }

    if not project_path.exists():
        result["error"] = "Project path does not exist."
        return result

    if not _is_git_repository(project_path):
        result["error"] = "Not a git repository."
        return result

    result["is_git_repo"] = True

    rc, branch, branch_err = _run(["branch", "--show-current"], project_path)
    if rc == -1 and branch_err == "git not found":
        result["error"] = "Git is not available."
        result["is_git_repo"] = False
        return result
    if rc == -1 and branch_err == "git command timed out":
        result["error"] = "Git command timed out."
        return result
    if rc == -1 and branch_err.startswith("forbidden git command"):
        result["error"] = branch_err
        return result
    if rc != 0 and branch_err:
        if "not a git repository" in branch_err.lower():
            result["is_git_repo"] = False
            result["error"] = "Not a git repository."
            return result
        if "permission denied" in branch_err.lower():
            result["error"] = "Permission denied."
            return result

    result["branch"] = branch if rc == 0 and branch else "(detached)"

    rc, status_out, status_err = _run(["status", "--short", "--branch"], project_path)
    if rc == 0 and status_out:
        parsed = _parse_status_output(status_out)
        result.update(parsed)
    elif rc == -1 and status_err:
        if status_err == "git command timed out":
            result["error"] = "Git command timed out."
        elif status_err == "git not found":
            result["error"] = "Git is not available."
            result["is_git_repo"] = False
        elif "permission denied" in status_err.lower():
            result["error"] = "Permission denied."

    rc, log_out, _ = _run(
        ["log", "-1", "--pretty=format:%h|%s|%ci"],
        project_path,
    )
    if rc == 0 and log_out:
        result.update(_parse_latest_commit(log_out))

    rc, commits_out, _ = _run(["log", "--oneline", "-5"], project_path)
    if rc == 0 and commits_out:
        result["recent_commits"] = _parse_recent_commits(commits_out)

    rc, remote_out, _ = _run(["remote", "-v"], project_path)
    if rc == 0 and remote_out:
        result["remote_url"] = _parse_remote_url(remote_out)

    return result
