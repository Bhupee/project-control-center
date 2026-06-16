"""Security utilities — path traversal prevention and protected-file detection."""
from __future__ import annotations

import fnmatch
import re
from pathlib import Path

from app.config import PROTECTED_PATTERNS

# ── Protected file detection ──────────────────────────────────────────────────

_SAFE_EXCEPTIONS: set[str] = {".env.example"}


def is_protected_file(filename: str) -> bool:
    """Return True if *filename* matches any protected pattern."""
    name = Path(filename).name.lower()
    if name in _SAFE_EXCEPTIONS:
        return False
    for pattern in PROTECTED_PATTERNS:
        if fnmatch.fnmatch(name, pattern.lower()):
            return True
    return False


# ── Path traversal prevention ─────────────────────────────────────────────────

def safe_join(base: Path, relative: str) -> Path | None:
    """
    Resolve *relative* against *base* and return the resolved Path only if it
    stays inside *base*.  Returns None on any traversal attempt.
    """
    try:
        resolved = (base / relative).resolve()
        base_resolved = base.resolve()
        resolved.relative_to(base_resolved)  # raises ValueError if outside
        return resolved
    except (ValueError, OSError):
        return None


def is_safe_path(base: Path, candidate: Path) -> bool:
    """Return True if *candidate* is strictly inside *base*."""
    try:
        candidate.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


# ── Secret masking in strings ─────────────────────────────────────────────────

_SECRET_RE = re.compile(
    r"((?:password|passwd|token|secret|api[_-]?key|access[_-]?key|private[_-]?key"
    r"|authorization|auth|bearer)\s*[:=]\s*)([^\s&\"']+)",
    re.IGNORECASE,
)

_URL_CREDENTIALS_RE = re.compile(
    r"(https?://)([^:@\s]+:[^@\s]+@)",
    re.IGNORECASE,
)


def mask_secrets(text: str) -> str:
    """Replace credential values with [REDACTED] in display strings."""
    text = _SECRET_RE.sub(lambda m: m.group(1) + "[REDACTED]", text)
    text = _URL_CREDENTIALS_RE.sub(lambda m: m.group(1) + "[REDACTED]@", text)
    return text
