"""Project folder scanner — metadata-only, read-only walks."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import IMPORTANT_FILES, LARGE_FILE_THRESHOLD_BYTES
from app.services.file_utils import is_ignored_folder, is_protected_file
from app.services.security import is_path_inside_root


def _format_mtime(path: Path) -> str | None:
    try:
        ts = path.stat().st_mtime
        return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except OSError:
        return None


def _file_metadata(file_path: Path, rel_path: str) -> dict[str, Any]:
    stat = file_path.stat()
    name = file_path.name
    return {
        "name": name,
        "relative_path": rel_path,
        "size": stat.st_size,
        "modified_at": _format_mtime(file_path),
        "important": name in IMPORTANT_FILES or name.lower() == "dockerfile",
        "protected": is_protected_file(file_path),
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
