"""File-system scanner — builds a tree, counts files, finds important/protected items."""
from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path
from typing import Any

from app.config import DEFAULT_IGNORED_FOLDERS, IMPORTANT_FILES
from app.security import is_protected_file


def _fmt_date(ts: float) -> str:
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")


def scan_directory(
    root: Path,
    ignored_folders: list[str] | None = None,
    max_depth: int = 8,
) -> dict[str, Any]:
    """
    Recursively scan *root* and return a structured result dict.

    Returns a dict with keys:
        exists, file_count, folder_count, tree, important_files,
        recent_files, protected_files, error
    """
    if ignored_folders is None:
        ignored_folders = DEFAULT_IGNORED_FOLDERS
    ignored_set = set(ignored_folders)

    result: dict[str, Any] = {
        "exists": False,
        "file_count": 0,
        "folder_count": 0,
        "tree": {},
        "important_files": [],
        "recent_files": [],
        "protected_files": [],
        "error": None,
    }

    if not root.exists():
        result["error"] = f"Path does not exist: {root}"
        return result

    if not root.is_dir():
        result["error"] = f"Path is not a directory: {root}"
        return result

    result["exists"] = True

    all_files: list[dict[str, Any]] = []

    def walk(path: Path, rel: str, depth: int) -> dict[str, Any] | None:
        if depth > max_depth:
            return None

        name = path.name
        try:
            stat = path.stat()
        except (PermissionError, OSError):
            return None

        if path.is_symlink():
            # Treat symlinks as files; do not follow
            return {
                "name": name,
                "relative_path": rel or name,
                "is_dir": False,
                "size": 0,
                "modified": "",
                "is_important": False,
                "is_protected": False,
                "is_symlink": True,
                "children": [],
            }

        if path.is_dir():
            if name in ignored_set:
                return None

            children = []
            try:
                entries = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
            except (PermissionError, OSError):
                entries = []

            for entry in entries:
                child_rel = f"{rel}/{entry.name}" if rel else entry.name
                child = walk(entry, child_rel, depth + 1)
                if child:
                    children.append(child)

            result["folder_count"] += 1
            return {
                "name": name,
                "relative_path": rel or name,
                "is_dir": True,
                "size": 0,
                "modified": _fmt_date(stat.st_mtime),
                "is_important": False,
                "is_protected": False,
                "is_symlink": False,
                "children": children,
            }
        else:
            is_protected = is_protected_file(name)
            is_important = name in IMPORTANT_FILES

            node: dict[str, Any] = {
                "name": name,
                "relative_path": rel or name,
                "is_dir": False,
                "size": stat.st_size,
                "modified": _fmt_date(stat.st_mtime),
                "is_important": is_important,
                "is_protected": is_protected,
                "is_symlink": False,
                "children": [],
            }

            result["file_count"] += 1
            all_files.append({"path": rel or name, "modified_ts": stat.st_mtime, "size": stat.st_size})

            if is_important:
                result["important_files"].append(rel or name)
            if is_protected:
                result["protected_files"].append(rel or name)

            return node

    root_rel = ""
    try:
        entries = sorted(root.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except (PermissionError, OSError) as exc:
        result["error"] = str(exc)
        return result

    children = []
    for entry in entries:
        node = walk(entry, entry.name, depth=1)
        if node:
            children.append(node)

    result["tree"] = {
        "name": root.name,
        "relative_path": "",
        "is_dir": True,
        "size": 0,
        "modified": "",
        "is_important": False,
        "is_protected": False,
        "is_symlink": False,
        "children": children,
    }

    # Recent 10 files by modification time
    all_files.sort(key=lambda f: f["modified_ts"], reverse=True)
    result["recent_files"] = all_files[:10]

    return result


def flatten_tree(node: dict[str, Any], files_only: bool = False) -> list[dict[str, Any]]:
    """Flatten a tree dict into a list of nodes."""
    result = []
    if not files_only or not node.get("is_dir"):
        result.append(node)
    for child in node.get("children", []):
        result.extend(flatten_tree(child, files_only=files_only))
    return result
