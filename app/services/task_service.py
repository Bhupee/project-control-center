"""TODO/FIXME/BUG task extraction service."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import TASK_MARKERS
from app.security import is_protected_file

TASK_RE = re.compile(
    r"\b(" + "|".join(TASK_MARKERS) + r")\b[:\s\-]*(.*)",
    re.IGNORECASE,
)

PRIORITY_HIGH = re.compile(r"\b(HIGH|P1|CRITICAL)\b", re.IGNORECASE)
PRIORITY_MEDIUM = re.compile(r"\b(MEDIUM|P2)\b", re.IGNORECASE)
PRIORITY_LOW = re.compile(r"\b(LOW|P3)\b", re.IGNORECASE)


def detect_priority(text: str) -> str:
    if PRIORITY_HIGH.search(text):
        return "High"
    if PRIORITY_MEDIUM.search(text):
        return "Medium"
    if PRIORITY_LOW.search(text):
        return "Low"
    return "Normal"


def extract_tasks_from_file(
    file_path: Path,
    relative_path: str,
    allowed_extensions: list[str],
    protected_patterns: list[str] | None = None,
) -> list[dict[str, Any]]:
    if is_protected_file(file_path.name, protected_patterns):
        return []
    if file_path.suffix.lower() not in allowed_extensions:
        return []

    try:
        content = file_path.read_text(encoding="utf-8", errors="ignore")
        mtime = datetime.fromtimestamp(file_path.stat().st_mtime, tz=timezone.utc).isoformat()
    except (OSError, UnicodeDecodeError):
        return []

    tasks = []
    for idx, line in enumerate(content.splitlines(), start=1):
        match = TASK_RE.search(line)
        if not match:
            continue
        marker = match.group(1).upper()
        task_text = match.group(2).strip()[:200]
        tasks.append({
            "marker": marker,
            "priority": detect_priority(line),
            "file_path": relative_path,
            "line_number": idx,
            "text": task_text,
            "modified_at": mtime,
        })
    return tasks


def scan_project_tasks(
    project_path: str,
    project_id: int,
    project_name: str,
    ignored_folders: list[str],
    allowed_extensions: list[str],
    protected_patterns: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Walk project and extract task markers from safe text files."""
    root = Path(project_path)
    if not root.exists():
        return []

    ignored = set(ignored_folders)
    all_tasks: list[dict[str, Any]] = []

    def walk(dir_path: Path, rel_base: str = "") -> None:
        try:
            entries = dir_path.iterdir()
        except (PermissionError, OSError):
            return

        for entry in entries:
            if entry.name in ignored:
                continue
            rel = f"{rel_base}/{entry.name}" if rel_base else entry.name
            try:
                if entry.is_dir():
                    walk(entry, rel)
                elif entry.is_file():
                    for task in extract_tasks_from_file(
                        entry, rel, allowed_extensions, protected_patterns
                    ):
                        task["project_id"] = project_id
                        task["project_name"] = project_name
                        all_tasks.append(task)
            except OSError:
                continue

    walk(root)
    return all_tasks
