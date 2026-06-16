"""Security helpers: path validation and secret masking for read-only search."""

from __future__ import annotations

import re
from pathlib import Path

SECRET_PATTERNS = [
    re.compile(r"(https?://)[^@\s]+@([^/\s]+)", re.IGNORECASE),
    re.compile(
        r"(token|password|secret|api[_-]?key)\s*[=:]\s*['\"]?([^\s'\"]{4,})",
        re.IGNORECASE,
    ),
    re.compile(r"(ghp_[A-Za-z0-9]{20,})"),
    re.compile(r"(xox[baprs]-[A-Za-z0-9-]+)"),
]


def normalize_relative_path(relative_path: str) -> str:
    """Normalize and validate a relative path segment."""
    if not relative_path or relative_path.strip() == "":
        return ""
    cleaned = relative_path.replace("\\", "/").strip("/")
    parts: list[str] = []
    for part in cleaned.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise ValueError("Path traversal is not allowed")
        parts.append(part)
    return "/".join(parts)


def resolve_safe_path(project_root: Path, relative_path: str) -> Path:
    """Resolve a relative path ensuring it stays inside project_root."""
    rel = normalize_relative_path(relative_path)
    root = project_root.resolve()
    target = (root / rel).resolve() if rel else root
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise ValueError("Path traversal is not allowed") from exc
    return target


def _is_absolute_path_input(relative_path: str) -> bool:
    """Return True when the input looks like an absolute filesystem path."""
    if not relative_path:
        return False
    normalized = relative_path.replace("\\", "/").strip()
    if normalized.startswith("/"):
        return True
    # Windows drive letter (e.g. C:\ or C:/)
    if len(normalized) >= 2 and normalized[1] == ":":
        return True
    return False


def resolve_safe_project_file(project_root: Path, relative_path: str) -> Path:
    """
    Resolve a relative file path inside project_root for read-only viewing.
    Rejects absolute paths, .. traversal, and symlinks that escape the root.
    """
    if not relative_path or not relative_path.strip():
        raise ValueError("File path is required")

    if _is_absolute_path_input(relative_path):
        raise ValueError("Absolute paths are not allowed")

    rel = normalize_relative_path(relative_path)
    root = project_root.resolve()
    candidate = root / rel

    if candidate.is_symlink():
        try:
            target = candidate.resolve()
        except OSError as exc:
            raise ValueError("Unable to resolve symlink") from exc
        if not is_path_inside_root(target, root):
            raise ValueError("Symlink target outside project root")
        return target

    target = candidate.resolve()
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise ValueError("Path traversal is not allowed") from exc
    return target


def is_path_inside_root(path: Path, root: Path) -> bool:
    """Return True when path resolves to a location under root."""
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except (OSError, ValueError):
        return False


def mask_secrets(text: str) -> str:
    """Mask likely secrets in displayed strings."""
    if not text:
        return text
    result = text
    result = SECRET_PATTERNS[0].sub(r"\1***@\2", result)
    result = SECRET_PATTERNS[1].sub(r"\1=***", result)
    result = SECRET_PATTERNS[2].sub("ghp_***", result)
    result = SECRET_PATTERNS[3].sub("xox***", result)
    result = re.sub(
        r"(https?://)([^:/@\s]+):([^@/\s]+)@",
        r"\1\2:***@",
        result,
        flags=re.IGNORECASE,
    )
    return result
