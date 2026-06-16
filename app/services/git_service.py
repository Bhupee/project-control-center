"""Git status service — safe, read-only git queries."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

from app.security import mask_secrets

_GIT_TIMEOUT = 10  # seconds


def _run(args: list[str], cwd: Path) -> tuple[int, str, str]:
    """Run a git sub-command and return (returncode, stdout, stderr)."""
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

    # Check if this is a git repo
    rc, _, _ = _run(["rev-parse", "--is-inside-work-tree"], project_path)
    if rc != 0:
        result["error"] = "Not a git repository."
        return result

    result["is_git_repo"] = True

    # Branch
    rc, branch, _ = _run(["branch", "--show-current"], project_path)
    result["branch"] = branch if rc == 0 else "unknown"

    # Status
    rc, status_out, _ = _run(["status", "--short", "--branch"], project_path)
    if rc == 0:
        lines = status_out.splitlines()
        branch_line = lines[0] if lines else ""

        # Parse ahead/behind from branch header
        ahead_m = re.search(r"ahead (\d+)", branch_line)
        behind_m = re.search(r"behind (\d+)", branch_line)
        if ahead_m:
            result["ahead"] = int(ahead_m.group(1))
        if behind_m:
            result["behind"] = int(behind_m.group(1))

        status_lines = []
        for line in lines[1:]:
            if len(line) >= 2:
                code = line[:2].strip()
                fname = line[3:].strip()
                if code == "??":
                    result["untracked_count"] += 1
                    status_lines.append({"state": "?", "file": fname})
                else:
                    result["modified_count"] += 1
                    status_lines.append({"state": code, "file": fname})

        result["status_lines"] = status_lines
        result["is_clean"] = (result["modified_count"] == 0 and result["untracked_count"] == 0)

    # Latest commit
    rc, log_out, _ = _run(
        ["log", "-1", "--pretty=format:%h|%s|%ci"],
        project_path,
    )
    if rc == 0 and log_out:
        parts = log_out.split("|", 2)
        if len(parts) == 3:
            result["latest_hash"] = parts[0]
            result["latest_message"] = parts[1]
            result["latest_date"] = parts[2][:10]

    # Recent commits
    rc, commits_out, _ = _run(
        ["log", "--oneline", "-10", "--pretty=format:%h|%s|%an|%ci"],
        project_path,
    )
    if rc == 0:
        commits = []
        for line in commits_out.splitlines():
            parts = line.split("|", 3)
            if len(parts) == 4:
                commits.append({
                    "hash": parts[0],
                    "message": parts[1],
                    "author": parts[2],
                    "date": parts[3][:10],
                })
        result["recent_commits"] = commits

    # Remote origin URL (mask credentials)
    rc, remote_out, _ = _run(["remote", "get-url", "origin"], project_path)
    if rc == 0:
        result["remote_url"] = mask_secrets(remote_out)
    else:
        # Try verbose fallback
        rc2, remote2, _ = _run(["remote", "-v"], project_path)
        if rc2 == 0:
            m = re.search(r"origin\s+(\S+)\s+\(fetch\)", remote2)
            if m:
                result["remote_url"] = mask_secrets(m.group(1))

    return result
