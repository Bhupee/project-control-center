"""Project folder scanner — metadata-only, read-only walks."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import LARGE_FILE_THRESHOLD_BYTES
from app.services.file_utils import (
    is_ignored_folder,
    is_important_file,
    is_previewable_metadata,
    is_protected_file,
)
from app.services.security import is_path_inside_root

TREE_MAX_DEPTH = 16


def _format_mtime(path: Path) -> str | None:
    try:
        ts = path.stat().st_mtime
        return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except OSError:
        return None


def _previewable_for_path(file_path: Path, size: int, *, symlink_unsafe: bool = False) -> bool:
    return is_previewable_metadata(
        file_path,
        size,
        protected=is_protected_file(file_path),
        symlink_unsafe=symlink_unsafe,
    )


def _file_metadata(file_path: Path, rel_path: str) -> dict[str, Any]:
    stat = file_path.stat()
    name = file_path.name
    size = stat.st_size
    protected = is_protected_file(file_path)
    return {
        "name": name,
        "relative_path": rel_path,
        "type": "file",
        "size": size,
        "modified_at": _format_mtime(file_path),
        "important": is_important_file(name),
        "protected": protected,
        "large": size > LARGE_FILE_THRESHOLD_BYTES,
        "previewable": _previewable_for_path(file_path, size),
        "symlink": False,
        "symlink_unsafe": False,
        "children": [],
    }


def _empty_tree_result(path_status: str, *, path_exists: bool = False, error: str = "") -> dict[str, Any]:
    return {
        "path_exists": path_exists,
        "path_status": path_status,
        "error": error,
        "tree": None,
        "stats": {
            "file_count": 0,
            "folder_count": 0,
            "protected_count": 0,
            "important_count": 0,
            "large_count": 0,
        },
    }


def _build_tree_node(
    path: Path,
    rel_path: str,
    resolved_root: Path,
    depth: int,
    stats: dict[str, int],
) -> dict[str, Any] | None:
    if depth > TREE_MAX_DEPTH:
        return None

    if path.is_symlink():
        try:
            target = path.resolve()
            unsafe = not is_path_inside_root(target, resolved_root)
        except OSError:
            unsafe = True
        try:
            stat = path.lstat()
        except OSError:
            return None
        stats["file_count"] += 1
        rel = rel_path or path.name
        previewable = False
        if not unsafe:
            try:
                target_path = path.resolve()
                if target_path.is_file():
                    previewable = _previewable_for_path(target_path, stat.st_size)
            except OSError:
                previewable = False
        return {
            "name": path.name,
            "relative_path": rel,
            "type": "file",
            "size": stat.st_size,
            "modified_at": _format_mtime(path),
            "important": False,
            "protected": is_protected_file(path),
            "large": stat.st_size > LARGE_FILE_THRESHOLD_BYTES,
            "previewable": previewable,
            "symlink": True,
            "symlink_unsafe": unsafe,
            "children": [],
        }

    if not is_path_inside_root(path, resolved_root):
        return None

    if path.is_file():
        try:
            node = _file_metadata(path, rel_path)
        except OSError:
            return None
        stats["file_count"] += 1
        if node["important"]:
            stats["important_count"] += 1
        if node["protected"]:
            stats["protected_count"] += 1
        if node["large"]:
            stats["large_count"] += 1
        return node

    if not path.is_dir():
        return None

    stats["folder_count"] += 1
    children: list[dict[str, Any]] = []
    error = ""

    try:
        entries = sorted(path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError:
        error = "permission denied"
        entries = []
    except OSError as exc:
        error = str(exc)
        entries = []

    for entry in entries:
        name = entry.name
        if path.is_dir() and is_ignored_folder(name):
            continue
        child_rel = f"{rel_path}/{name}" if rel_path else name
        child = _build_tree_node(entry, child_rel, resolved_root, depth + 1, stats)
        if child is not None:
            children.append(child)

    return {
        "name": path.name if rel_path else resolved_root.name,
        "relative_path": rel_path,
        "type": "directory",
        "size": None,
        "modified_at": _format_mtime(path),
        "important": False,
        "protected": False,
        "large": False,
        "previewable": False,
        "symlink": False,
        "symlink_unsafe": False,
        "error": error,
        "children": children,
    }


def build_file_tree(root: Path) -> dict[str, Any]:
    """
    Build a nested metadata-only file tree for a project root.
    Never reads file contents. Does not follow symlinks into targets.
    """
    if not root.exists():
        return _empty_tree_result("missing", error="Project path does not exist.")

    if not root.is_dir():
        return _empty_tree_result("not a directory", path_exists=True, error="Path is not a directory.")

    try:
        resolved_root = root.resolve()
    except OSError as exc:
        return _empty_tree_result("permission denied", error=str(exc))

    stats = {
        "file_count": 0,
        "folder_count": 0,
        "protected_count": 0,
        "important_count": 0,
        "large_count": 0,
    }
    tree = _build_tree_node(resolved_root, "", resolved_root, 0, stats)
    if tree is None:
        return _empty_tree_result("permission denied", error="Unable to read project root.")

    return {
        "path_exists": True,
        "path_status": "accessible",
        "error": "",
        "tree": tree,
        "stats": stats,
    }


def scan_project(root: Path) -> dict[str, Any]:
    """
    Walk a project directory and collect metadata counts and file lists.
    Never reads file contents.
    """
    result: dict[str, Any] = {
        "path_exists": False,
        "path_status": "missing",
        "file_count": 0,
        "folder_count": 0,
        "important_files": [],
        "protected_files": [],
        "recent_files": [],
        "large_files": [],
        "all_files": [],
    }

    if not root.exists():
        result["path_status"] = "missing"
        return result

    if not root.is_dir():
        result["path_exists"] = True
        result["path_status"] = "not a directory"
        return result

    try:
        resolved_root = root.resolve()
    except OSError:
        result["path_status"] = "permission denied"
        return result

    result["path_exists"] = True
    result["path_status"] = "accessible"
    all_files: list[dict[str, Any]] = []

    for dirpath, dirnames, filenames in root.walk():
        dirnames[:] = [d for d in dirnames if not is_ignored_folder(d)]
        current = Path(dirpath)
        if not is_path_inside_root(current, resolved_root):
            continue

        if current != resolved_root:
            result["folder_count"] += 1

        for filename in filenames:
            file_path = current / filename
            if not is_path_inside_root(file_path, resolved_root):
                continue

            is_dotfile = filename.startswith(".")
            if is_dotfile and not is_protected_file(file_path):
                continue

            try:
                meta = _file_metadata(file_path, file_path.relative_to(resolved_root).as_posix())
            except OSError:
                continue

            result["file_count"] += 1
            all_files.append(meta)

            if meta["important"]:
                result["important_files"].append(meta)
            if meta["protected"]:
                result["protected_files"].append(
                    {
                        "name": meta["name"],
                        "relative_path": meta["relative_path"],
                        "size": meta["size"],
                        "modified_at": meta["modified_at"],
                    }
                )

    result["all_files"] = all_files
    result["recent_files"] = sorted(
        [f for f in all_files if f.get("modified_at")],
        key=lambda item: item["modified_at"],
        reverse=True,
    )[:15]

    result["large_files"] = [
        {
            "name": f["name"],
            "relative_path": f["relative_path"],
            "size": f["size"],
            "modified_at": f["modified_at"],
        }
        for f in all_files
        if f["size"] > LARGE_FILE_THRESHOLD_BYTES
    ]

    return result
