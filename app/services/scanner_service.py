"""Project folder scanner service."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import DEFAULT_IMPORTANT_FILES
from app.security import is_protected_file


def _format_mtime(path: Path) -> str | None:
    try:
        ts = path.stat().st_mtime
        return datetime.fromtimestamp(ts, tz=timezone.utc).isoformat()
    except OSError:
        return None


def _should_ignore(name: str, ignored_folders: set[str]) -> bool:
    return name in ignored_folders


def scan_project(
    project_path: str,
    ignored_folders: list[str] | None = None,
    protected_patterns: list[str] | None = None,
    max_depth: int = 12,
) -> dict[str, Any]:
    """Scan a project directory and return counts, tree, and file metadata."""
    ignored = set(ignored_folders or [])
    root = Path(project_path)
    result: dict[str, Any] = {
        "file_count": 0,
        "folder_count": 0,
        "tree": None,
        "important_files": [],
        "recent_files": [],
        "protected_files": [],
        "path_exists": False,
        "path_error": None,
    }

    if not root.exists():
        result["path_error"] = "Path does not exist"
        return result

    if not root.is_dir():
        result["path_error"] = "Path is not a directory"
        return result

    result["path_exists"] = True
    all_files: list[dict[str, Any]] = []

    def walk(dir_path: Path, rel_base: str = "", depth: int = 0) -> dict[str, Any] | None:
        if depth > max_depth:
            return None
        name = dir_path.name if rel_base else dir_path.name
        try:
            if not dir_path.is_dir():
                return None
        except OSError:
            return None

        children: list[dict[str, Any]] = []
        try:
            entries = sorted(dir_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
        except PermissionError:
            return {"name": name, "type": "dir", "relative_path": rel_base, "children": [], "error": "Permission denied"}
        except OSError as exc:
            return {"name": name, "type": "dir", "relative_path": rel_base, "children": [], "error": str(exc)}

        for entry in entries:
            entry_name = entry.name
            if _should_ignore(entry_name, ignored):
                continue

            rel = f"{rel_base}/{entry_name}" if rel_base else entry_name

            try:
                if entry.is_symlink():
                    children.append({
                        "name": entry_name,
                        "type": "symlink",
                        "relative_path": rel,
                        "target": os.readlink(entry),
                    })
                    continue
                stat = entry.stat()
            except OSError:
                continue

            if entry.is_dir():
                result["folder_count"] += 1
                child = walk(entry, rel, depth + 1)
                if child:
                    children.append(child)
            else:
                result["file_count"] += 1
                protected = is_protected_file(entry_name, protected_patterns)
                important = entry_name in DEFAULT_IMPORTANT_FILES
                mtime = _format_mtime(entry)
                file_info = {
                    "name": entry_name,
                    "type": "file",
                    "relative_path": rel,
                    "size": stat.st_size,
                    "modified_at": mtime,
                    "important": important,
                    "protected": protected,
                }
                children.append(file_info)
                all_files.append(file_info)
                if important:
                    result["important_files"].append(file_info)
                if protected:
                    result["protected_files"].append({
                        "name": entry_name,
                        "relative_path": rel,
                        "size": stat.st_size,
                        "modified_at": mtime,
                    })

        return {
            "name": name,
            "type": "dir",
            "relative_path": rel_base,
            "children": children,
        }

    tree = walk(root)
    result["tree"] = tree

    sorted_files = sorted(
        [f for f in all_files if f.get("modified_at")],
        key=lambda f: f["modified_at"],
        reverse=True,
    )
    result["recent_files"] = sorted_files[:15]
    return result
