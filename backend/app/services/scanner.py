"""Read-only filesystem scanner.

Walks a directory tree and returns a nested dict suitable for JSON serialisation.
No file contents are read — this is strictly a structural scanner.
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional

from ..config import settings
from .patterns import is_important, is_protected

# Directories that are never descended into
_IGNORE: frozenset[str] = frozenset([
    "node_modules",
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "dist",
    "build",
    ".next",
    "out",
    "coverage",
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    ".eggs",
    ".cache",
    ".ruff_cache",
    ".pio",
    ".gradle",
    ".idea",
    ".vscode",
    "target",
    "vendor",
])


def scan_tree(
    root: Path,
    depth: int = 0,
    *,
    max_depth: int | None = None,
    _counters: dict[str, int] | None = None,
) -> Optional[dict]:
    """Recursively scan *root* and return a nested dict, or ``None`` on error.

    Args:
        root: Directory or file to scan.
        depth: Current recursion depth (callers should leave at 0).
        max_depth: Override the config value for tests.
        _counters: Internal mutable counters shared across the recursion.

    Returns:
        A dict with keys ``name``, ``type``, and (for files) ``size`` or
        (for directories) ``children``.  Returns ``None`` if the path cannot
        be accessed or the file-count limit has been reached.
    """
    if max_depth is None:
        max_depth = settings.scanner_max_depth
    if _counters is None:
        _counters = {"files": 0, "dirs": 0, "size": 0}

    if depth > max_depth:
        return None

    # Symlinks are skipped to avoid loops
    if root.is_symlink():
        return None

    try:
        stat = root.stat()
    except (PermissionError, FileNotFoundError, OSError):
        return None

    name = root.name

    if root.is_file():
        if _counters["files"] >= settings.scanner_max_files:
            return None
        _counters["files"] += 1
        _counters["size"] += stat.st_size
        return {
            "name": name,
            "type": "file",
            "size": stat.st_size,
            "modified": stat.st_mtime,
            "important": is_important(name),
            "protected": is_protected(name),
        }

    if not root.is_dir():
        return None

    _counters["dirs"] += 1

    try:
        raw_entries = list(root.iterdir())
    except (PermissionError, OSError):
        return {"name": name, "type": "dir", "children": [], "modified": stat.st_mtime}

    # Directories first, then files; each group alphabetically
    raw_entries.sort(key=lambda e: (e.is_file(), e.name.lower()))

    children: list[dict] = []
    for entry in raw_entries:
        if entry.name in _IGNORE or entry.name.startswith("."):
            continue
        if _counters["files"] >= settings.scanner_max_files:
            break
        child = scan_tree(entry, depth + 1, max_depth=max_depth, _counters=_counters)
        if child is not None:
            children.append(child)

    return {"name": name, "type": "dir", "children": children, "modified": stat.st_mtime}


def compute_tree_stats(tree: dict) -> dict[str, int]:
    """Walk a scanned tree dict and return aggregate stats."""
    stats = {"total_files": 0, "total_dirs": 0, "total_size_bytes": 0}

    def _walk(node: dict) -> None:
        if node["type"] == "file":
            stats["total_files"] += 1
            stats["total_size_bytes"] += node.get("size") or 0
        else:
            stats["total_dirs"] += 1
            for child in node.get("children") or []:
                _walk(child)

    _walk(tree)
    return stats
