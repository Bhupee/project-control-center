"""Task extraction service — scans files for TODO/FIXME/BUG/HACK/NOTE markers."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any

from app.config import (
    ALLOWED_TEXT_EXTENSIONS,
    DEFAULT_IGNORED_FOLDERS,
    HIGH_PRIORITY_KEYWORDS,
    LOW_PRIORITY_KEYWORDS,
    MEDIUM_PRIORITY_KEYWORDS,
)
from app.security import is_protected_file

_MARKER_RE = re.compile(
    r"\b(TODO|FIXME|BUG|HACK|NOTE|REVIEW|WARNING)\b[:\s]*(.*)",
    re.IGNORECASE,
)

_MAX_FILE_BYTES = 2 * 1024 * 1024  # 2 MB


def _detect_priority(text: str) -> str:
    upper = text.upper()
    for kw in HIGH_PRIORITY_KEYWORDS:
        if kw in upper:
            return "High"
    for kw in MEDIUM_PRIORITY_KEYWORDS:
        if kw in upper:
            return "Medium"
    for kw in LOW_PRIORITY_KEYWORDS:
        if kw in upper:
            return "Low"
    return "Normal"


def extract_tasks(
    project_id: int,
    project_name: str,
    project_path: Path,
    ignored_folders: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Walk *project_path* and extract all task markers."""
    if ignored_folders is None:
        ignored_folders = DEFAULT_IGNORED_FOLDERS
    ignored_set = set(ignored_folders)

    tasks: list[dict[str, Any]] = []

    if not project_path.exists():
        return tasks

    def walk(directory: Path, rel_base: str) -> None:
        try:
            entries = sorted(directory.iterdir(), key=lambda p: p.name.lower())
        except (PermissionError, OSError):
            return

        for entry in entries:
            name = entry.name
            rel = f"{rel_base}/{name}" if rel_base else name

            if entry.is_symlink():
                continue

            if entry.is_dir():
                if name in ignored_set or name.startswith("."):
                    continue
                walk(entry, rel)
                continue

            # Skip protected and non-text files
            if is_protected_file(name):
                continue
            if entry.suffix.lower() not in ALLOWED_TEXT_EXTENSIONS:
                continue

            try:
                if entry.stat().st_size > _MAX_FILE_BYTES:
                    continue
                mtime = entry.stat().st_mtime
                modified_at = datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
            except (PermissionError, OSError):
                continue

            try:
                lines = entry.read_text(encoding="utf-8", errors="replace").splitlines()
            except (PermissionError, OSError):
                continue

            for line_no, line in enumerate(lines, start=1):
                m = _MARKER_RE.search(line)
                if m:
                    marker = m.group(1).upper()
                    raw_text = m.group(2).strip()
                    tasks.append({
                        "project_id": project_id,
                        "project_name": project_name,
                        "marker": marker,
                        "priority": _detect_priority(raw_text),
                        "file_path": rel,
                        "line_number": line_no,
                        "text": raw_text[:200],
                        "modified_at": modified_at,
                    })

    walk(project_path, "")
    return tasks
