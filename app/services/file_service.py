"""File viewer service — safe, read-only file content retrieval."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from app.config import ALLOWED_TEXT_EXTENSIONS, MAX_PREVIEW_BYTES
from app.security import is_protected_file, safe_join

_BINARY_CHECK_BYTES = 8192


def _is_binary(path: Path) -> bool:
    """Heuristic binary check — look for null bytes in first 8 KB."""
    try:
        with open(path, "rb") as fh:
            chunk = fh.read(_BINARY_CHECK_BYTES)
        return b"\x00" in chunk
    except OSError:
        return True


def get_file_info(project_root: Path, relative_path: str, max_bytes: int = MAX_PREVIEW_BYTES) -> dict[str, Any]:
    """
    Return safe file content and metadata for *relative_path* inside *project_root*.

    Never returns content for protected files, binary files, or files exceeding
    *max_bytes*.
    """
    result: dict[str, Any] = {
        "relative_path": relative_path,
        "name": "",
        "size": 0,
        "modified": "",
        "extension": "",
        "is_protected": False,
        "is_binary": False,
        "is_too_large": False,
        "content": None,
        "is_markdown": False,
        "error": None,
        "warning": None,
    }

    resolved = safe_join(project_root, relative_path)
    if resolved is None:
        result["error"] = "Invalid or unsafe path."
        return result

    if not resolved.exists():
        result["error"] = "File not found."
        return result

    if resolved.is_dir():
        result["error"] = "Path is a directory, not a file."
        return result

    name = resolved.name
    result["name"] = name
    result["extension"] = resolved.suffix.lower()

    try:
        stat = resolved.stat()
        result["size"] = stat.st_size
        from datetime import datetime
        result["modified"] = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
    except OSError as exc:
        result["error"] = f"Cannot read file metadata: {exc}"
        return result

    # Protected file check
    if is_protected_file(name):
        result["is_protected"] = True
        result["warning"] = "Protected file — content hidden for safety."
        return result

    # Extension check
    ext = resolved.suffix.lower()
    if ext not in ALLOWED_TEXT_EXTENSIONS:
        result["is_binary"] = True
        result["warning"] = f"File type '{ext}' is not supported for preview."
        return result

    # Binary heuristic
    if _is_binary(resolved):
        result["is_binary"] = True
        result["warning"] = "Binary file — preview not available."
        return result

    # Size check
    if stat.st_size > max_bytes:
        result["is_too_large"] = True
        result["warning"] = f"File is too large ({stat.st_size:,} bytes). Max preview size is {max_bytes:,} bytes."
        return result

    # Read content
    try:
        content = resolved.read_text(encoding="utf-8", errors="replace")
    except (PermissionError, OSError) as exc:
        result["error"] = f"Permission denied: {exc}"
        return result

    result["content"] = content
    result["is_markdown"] = ext == ".md"
    return result
