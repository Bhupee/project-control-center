"""Extract TODO / FIXME / BUG and related markers from project source files."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import TASK_MARKERS
from app.services.file_utils import is_ignored_folder, read_text_preview, should_skip_file


MARKER_PATTERN = re.compile(
    r"\b(" + "|".join(TASK_MARKERS) + r")\b[:\s]*(.*)",
    re.IGNORECASE,
)

PRIORITY_HIGH = re.compile(r"\b(HIGH|P1|CRITICAL)\b", re.IGNORECASE)
PRIORITY_MEDIUM = re.compile(r"\b(MEDIUM|P2)\b", re.IGNORECASE)
PRIORITY_LOW = re.compile(r"\b(LOW|P3)\b", re.IGNORECASE)


@dataclass
class TaskItem:
    project_id: str
    project: str
    project_type: str
    marker: str
    priority: str
    file_path: str
    line: int
    text: str
    modified: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def detect_priority(task_text: str) -> str:
    """Map inline priority hints to Normal / Low / Medium / High."""
    if PRIORITY_HIGH.search(task_text):
        return "High"
    if PRIORITY_MEDIUM.search(task_text):
        return "Medium"
    if PRIORITY_LOW.search(task_text):
        return "Low"
    return "Normal"


def _format_mtime(mtime: float) -> str:
    return datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def extract_tasks_from_text(
    content: str,
    *,
    rel_path: str,
    project_id: str,
    project_name: str,
    project_type: str,
    modified: str,
) -> list[TaskItem]:
    """Scan line-oriented text for supported markers."""
    tasks: list[TaskItem] = []
    for line_no, line in enumerate(content.splitlines(), start=1):
        match = MARKER_PATTERN.search(line)
        if not match:
            continue
        marker = match.group(1).upper()
        text = match.group(2).strip()[:500]
        tasks.append(
            TaskItem(
                project_id=project_id,
                project=project_name,
                project_type=project_type,
                marker=marker,
                priority=detect_priority(text),
                file_path=rel_path,
                line=line_no,
                text=text,
                modified=modified,
            )
        )
    return tasks


def extract_tasks_from_file(
    file_path: Path,
    *,
    root: Path,
    project_id: str,
    project_name: str,
    project_type: str,
) -> list[TaskItem]:
    """Extract tasks from a single file on disk."""
    try:
        stat = file_path.stat()
    except OSError:
        return []

    if should_skip_file(file_path, stat.st_size):
        return []

    content = read_text_preview(file_path)
    if content is None:
        return []

    rel_path = file_path.relative_to(root).as_posix()
    modified = _format_mtime(stat.st_mtime)
    return extract_tasks_from_text(
        content,
        rel_path=rel_path,
        project_id=project_id,
        project_name=project_name,
        project_type=project_type,
        modified=modified,
    )


def extract_tasks_from_directory(
    root: Path,
    *,
    project_id: str,
    project_name: str,
    project_type: str,
) -> list[TaskItem]:
    """Walk a project directory and collect all task markers."""
    if not root.exists() or not root.is_dir():
        return []

    tasks: list[TaskItem] = []
    for dirpath, dirnames, filenames in root.walk():
        dirnames[:] = [d for d in dirnames if not is_ignored_folder(d)]

        for filename in filenames:
            if filename.startswith("."):
                continue
            file_path = dirpath / filename
            tasks.extend(
                extract_tasks_from_file(
                    file_path,
                    root=root,
                    project_id=project_id,
                    project_name=project_name,
                    project_type=project_type,
                )
            )
    return tasks


def extract_tasks_for_project(project: dict[str, Any]) -> list[TaskItem]:
    """
    Extract tasks for a registered project.
    Returns an empty list when the path is missing or no markers are found.
    """
    project_path = project.get("path")
    if not project_path:
        return []

    root = Path(project_path)
    if not root.exists():
        return []

    return extract_tasks_from_directory(
        root,
        project_id=project["id"],
        project_name=project["name"],
        project_type=project.get("project_type") or project.get("language", "Unknown"),
    )


def count_markers(tasks: list[TaskItem]) -> dict[str, int]:
    """Count tasks grouped by marker type."""
    counts = {marker: 0 for marker in TASK_MARKERS}
    for task in tasks:
        counts[task.marker] = counts.get(task.marker, 0) + 1
    return counts


def filter_tasks(
    tasks: list[TaskItem],
    *,
    project_id: str | None = None,
    project_type: str | None = None,
    marker: str | None = None,
    priority: str | None = None,
    search: str | None = None,
) -> list[TaskItem]:
    """Apply UI filter parameters to a task list."""
    result = tasks

    if project_id:
        result = [t for t in result if t.project_id == project_id]

    if project_type:
        result = [t for t in result if t.project_type == project_type]

    if marker:
        result = [t for t in result if t.marker == marker.upper()]

    if priority:
        result = [t for t in result if t.priority == priority]

    if search:
        needle = search.lower()
        result = [
            t
            for t in result
            if needle in t.text.lower()
            or needle in t.file_path.lower()
            or needle in t.project.lower()
        ]

    return result
