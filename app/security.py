"""Security helpers: path validation, protected files, secret masking."""

from __future__ import annotations

import fnmatch
import re
from pathlib import Path

from app.config import DEFAULT_PROTECTED_PATTERNS

SECRET_PATTERNS = [
  re.compile(r"(https?://)[^@\s]+@([^/\s]+)", re.IGNORECASE),
  re.compile(r"(token|password|secret|api[_-]?key)\s*[=:]\s*['\"]?([^\s'\"]{4,})", re.IGNORECASE),
  re.compile(r"(ghp_[A-Za-z0-9]{20,})"),
  re.compile(r"(xox[baprs]-[A-Za-z0-9-]+)"),
]


def normalize_relative_path(relative_path: str) -> str:
    """Normalize and validate a relative path segment."""
    if not relative_path or relative_path.strip() == "":
        return ""
    cleaned = relative_path.replace("\\", "/").strip("/")
    parts = []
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


def is_protected_file(name: str, patterns: list[str] | None = None) -> bool:
    """Check if a filename matches protected patterns."""
    patterns = patterns or DEFAULT_PROTECTED_PATTERNS
    basename = Path(name).name
    for pattern in patterns:
        if fnmatch.fnmatch(basename, pattern):
            return True
        if fnmatch.fnmatch(name, pattern):
            return True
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
    # Mask tokens in URLs like https://user:token@host
    result = re.sub(
        r"(https?://)([^:/@\s]+):([^@/\s]+)@",
        r"\1\2:***@",
        result,
        flags=re.IGNORECASE,
    )
    return result


def is_binary_content(sample: bytes) -> bool:
    """Heuristic check for binary file content."""
    if not sample:
        return False
    if b"\x00" in sample[:8192]:
        return True
    text_chars = sum(1 for b in sample[:8192] if 32 <= b <= 126 or b in (9, 10, 13))
    return text_chars / min(len(sample), 8192) < 0.85
