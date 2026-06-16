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
