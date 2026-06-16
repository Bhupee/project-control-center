"""Secure read-only file viewer.

All path-security checks for serving file content are centralised here.
No filesystem write operations are performed anywhere in this module.

Security model
--------------
* Path traversal — resolved path must be a strict descendant of project_root.
* Symlink safety — each symlink component must resolve inside project_root.
* Protected files — content is never returned; metadata only.
* Binary detection — null-byte heuristic on the first 8 KB.
* Size limit — configurable; defaults to 1 MB.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Literal, Optional

from ..config import settings
from .patterns import is_important, is_protected


# ── Binary detection ──────────────────────────────────────────────────────────

def is_binary_content(data: bytes) -> bool:
    """Heuristic: return ``True`` if *data* appears to be binary.

    Strategy:
    - Null byte (``\\x00``) anywhere in the first 8 KB → definitive binary.
    - High ratio of low-ASCII *control* characters (excluding HT/LF/CR) →
      likely binary.  High bytes (≥ 0x80) are NOT penalised because they are
      valid in UTF-8 / Latin-1 text.
    """
    sample = data[:8192]
    if b"\x00" in sample:
        return True
    if not sample:
        return False
    # Count C0 control characters that should never appear in normal text
    control_chars = sum(1 for b in sample if b < 32 and b not in (9, 10, 13))
    return (control_chars / len(sample)) > 0.10


# ── Path safety ───────────────────────────────────────────────────────────────

def resolve_safe_path(project_root: Path, relative_path: str) -> Path:
    """Resolve *relative_path* within *project_root* with full security checks.

    Args:
        project_root: Absolute path to the registered project directory.
        relative_path: User-supplied relative path (e.g. ``"src/main.py"``).

    Returns:
        The resolved absolute ``Path`` if safe.

    Raises:
        ValueError: if the path is empty, escapes the project root, or if any
                    symlink component points outside the root.
    """
    if not relative_path or not relative_path.strip():
        raise ValueError("Path must not be empty")

    clean = relative_path.strip()

    # Reject absolute paths (Unix and Windows) before any stripping
    if clean.startswith("/") or clean.startswith("\\") or (
        len(clean) >= 2 and clean[1] == ":"
    ):
        raise ValueError("Absolute paths are not allowed; provide a relative path")

    # Strip any remaining leading separators
    clean = clean.lstrip("/").lstrip("\\")

    if not clean or clean in (".", ".."):
        raise ValueError("Invalid path")

    # Resolve follows all symlinks; the result is guaranteed absolute
    resolved = (project_root / clean).resolve()
    resolved_root = project_root.resolve()

    root_str = str(resolved_root)
    resolved_str = str(resolved)

    # Must equal root (shouldn't happen for a file, but guard anyway) or be
    # a strict descendant — use os.sep suffix to avoid prefix collisions
    # e.g. /foo/bar must not match /foo/bar-extra
    if resolved_str != root_str and not resolved_str.startswith(root_str + os.sep):
        raise ValueError("Path traversal: resolved path escapes project root")

    # Walk each path component upward to check individual symlinks
    current = resolved
    while True:
        if current.is_symlink():
            link_target = current.resolve()
            lt_str = str(link_target)
            if lt_str != root_str and not lt_str.startswith(root_str + os.sep):
                raise ValueError("Symlink escapes project root")
        if current == resolved_root or current == current.parent:
            break
        current = current.parent

    return resolved


# ── File reading ──────────────────────────────────────────────────────────────

_PreviewType = Literal["text", "markdown", "protected", "binary", "too_large", "error"]


def read_file_safe(project_root: Path, relative_path: str) -> dict:
    """Read a file safely, applying all security checks in order.

    Returns a flat dict matching the ``FileViewResponse`` Pydantic schema.
    The ``content`` key is ``None`` for all non-text preview types.
    """
    result: dict = {
        "path": relative_path,
        "name": Path(relative_path).name,
        "size": None,
        "modified": None,
        "is_protected": False,
        "is_important": False,
        "is_binary": False,
        "is_markdown": False,
        "content": None,
        "line_count": None,
        "error": None,
        "preview_type": "error",
    }

    # ── 1. Resolve and validate path ──────────────────────────────────────────
    try:
        safe_path = resolve_safe_path(project_root, relative_path)
    except ValueError as exc:
        result["error"] = str(exc)
        return result

    # ── 2. Must exist and be a regular file ───────────────────────────────────
    if not safe_path.exists():
        result["error"] = "File not found"
        return result

    if not safe_path.is_file():
        result["error"] = "Path is not a file"
        return result

    # ── 3. Stat ───────────────────────────────────────────────────────────────
    try:
        stat = safe_path.stat()
    except OSError as exc:
        result["error"] = f"Cannot stat file: {exc}"
        return result

    filename = safe_path.name
    result["size"] = stat.st_size
    result["modified"] = stat.st_mtime
    result["is_protected"] = is_protected(filename)
    result["is_important"] = is_important(filename)

    # ── 4. Protected: return metadata only ────────────────────────────────────
    if result["is_protected"]:
        result["preview_type"] = "protected"
        result["error"] = "Protected file: contents hidden for safety"
        return result

    # ── 5. Size limit ─────────────────────────────────────────────────────────
    limit = settings.file_max_preview_bytes
    if stat.st_size > limit:
        result["preview_type"] = "too_large"
        result["error"] = (
            f"File too large for preview "
            f"({stat.st_size:,} B > {limit:,} B limit)"
        )
        return result

    # ── 6. Read raw bytes ─────────────────────────────────────────────────────
    try:
        raw = safe_path.read_bytes()
    except PermissionError:
        result["error"] = "Permission denied"
        return result
    except OSError as exc:
        result["error"] = f"Read error: {exc}"
        return result

    # ── 7. Binary check ───────────────────────────────────────────────────────
    if is_binary_content(raw):
        result["is_binary"] = True
        result["preview_type"] = "binary"
        result["error"] = "Binary file: content preview not available"
        return result

    # ── 8. Decode text ────────────────────────────────────────────────────────
    text: Optional[str] = None
    for encoding in ("utf-8", "latin-1"):
        try:
            text = raw.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if text is None:
        result["is_binary"] = True
        result["preview_type"] = "binary"
        result["error"] = "Unsupported file encoding"
        return result

    # ── 9. Success ────────────────────────────────────────────────────────────
    name_lower = filename.lower()
    is_md = name_lower.endswith(".md") or name_lower.endswith(".markdown")
    result["is_markdown"] = is_md
    result["content"] = text
    result["line_count"] = len(text.splitlines()) or (1 if text else 0)
    result["preview_type"] = "markdown" if is_md else "text"
    return result
