"""Filesystem helpers for safe, read-only scanning."""

from __future__ import annotations

import fnmatch
from pathlib import Path

from app.config import (
    IGNORED_FOLDERS,
    MAX_FILE_PREVIEW_BYTES,
    MAX_FILE_VIEWER_BYTES,
    PREVIEW_EXTENSIONS,
    PROTECTED_FILES,
    PROTECTED_PATTERNS,
    SAFE_TEXT_EXTENSIONS,
)


def is_ignored_folder(name: str) -> bool:
    """Return True if a directory entry should be skipped."""
    return name in IGNORED_FOLDERS


def is_protected_file(file_path: Path | str) -> bool:
    """Return True if the file must not be scanned or previewed."""
    path = Path(file_path)
    name = path.name
    if name in PROTECTED_FILES:
        return True
    lower = name.lower()
    if lower.endswith((".pem", ".key", ".p12", ".pfx")):
        return True
    for pattern in PROTECTED_PATTERNS:
        if fnmatch.fnmatch(name, pattern):
            return True
        if fnmatch.fnmatch(lower, pattern.lower()):
            return True
    return False


def is_important_file(name: str) -> bool:
    from app.config import IMPORTANT_FILES

    return name in IMPORTANT_FILES or name.lower() == "dockerfile"


def has_preview_extension(file_path: Path | str) -> bool:
    """Return True when the file extension is allowed for the file viewer."""
    return Path(file_path).suffix.lower() in PREVIEW_EXTENSIONS


def is_previewable_metadata(
    file_path: Path | str,
    size: int,
    *,
    protected: bool = False,
    symlink_unsafe: bool = False,
) -> bool:
    """Tree-level preview check without reading file contents."""
    if protected or symlink_unsafe:
        return False
    if is_protected_file(file_path):
        return False
    if not has_preview_extension(file_path):
        return False
    if size > MAX_FILE_VIEWER_BYTES:
        return False
    return True


def has_safe_text_extension(file_path: Path | str) -> bool:
    """Return True when the file extension is in the safe-text allowlist."""
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix in SAFE_TEXT_EXTENSIONS:
        return True
    if path.name.lower() == "dockerfile":
        return True
    return False


def is_binary_content(content: bytes) -> bool:
    """Heuristic: NUL bytes in the preview window indicate binary content."""
    if not content:
        return False
    return b"\x00" in content


def should_skip_file(file_path: Path, size: int | None = None) -> bool:
    """Combine protected-file, extension, and size checks."""
    if is_protected_file(file_path):
        return True
    if not has_safe_text_extension(file_path):
        return True
    if size is not None and size > MAX_FILE_PREVIEW_BYTES:
        return True
    return False


def read_text_preview(file_path: Path) -> str | None:
    """
    Read a bounded UTF-8 preview of a text file.
    Returns None when the file should be skipped or cannot be decoded.
    """
    try:
        stat = file_path.stat()
    except OSError:
        return None

    if should_skip_file(file_path, stat.st_size):
        return None

    read_size = min(stat.st_size, MAX_FILE_PREVIEW_BYTES)
    try:
        with file_path.open("rb") as handle:
            raw = handle.read(read_size)
    except OSError:
        return None

    if is_binary_content(raw):
        return None

    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return None
