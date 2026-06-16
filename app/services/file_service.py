"""Read-only file preview for the secure file viewer."""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import MAX_FILE_VIEWER_BYTES, PREVIEW_EXTENSIONS
from app.services.file_utils import (
    has_preview_extension,
    is_binary_content,
    is_protected_file,
)
from app.services.security import mask_secrets, resolve_safe_project_file


def _format_mtime(path: Path) -> str | None:
    try:
        ts = path.stat().st_mtime
        return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    except OSError:
        return None


def _empty_preview(*, error: str = "", warning: str = "", blocked: bool = False, **extra: Any) -> dict[str, Any]:
    result: dict[str, Any] = {
        "name": "",
        "relative_path": "",
        "size": 0,
        "modified_at": None,
        "extension": "",
        "is_text": False,
        "is_markdown": False,
        "line_count": 0,
        "lines": [],
        "rendered_markdown": "",
        "error": error,
        "warning": warning,
        "blocked": blocked,
    }
    result.update(extra)
    return result


def _render_markdown_safe(text: str) -> str:
    """Minimal markdown rendering with HTML escaping and no script/external assets."""
    parts: list[str] = []
    in_code = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            if in_code:
                parts.append("</pre>")
                in_code = False
            else:
                parts.append('<pre class="md-code-block">')
                in_code = True
            continue

        escaped = html.escape(line)
        if in_code:
            parts.append(escaped)
            continue

        if escaped.startswith("# "):
            parts.append(f"<h1>{escaped[2:]}</h1>")
        elif escaped.startswith("## "):
            parts.append(f"<h2>{escaped[3:]}</h2>")
        elif escaped.startswith("### "):
            parts.append(f"<h3>{escaped[4:]}</h3>")
        elif not escaped.strip():
            parts.append("")
        else:
            inline = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
            inline = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", inline)
            parts.append(f"<p>{inline}</p>")

    if in_code:
        parts.append("</pre>")
    return "\n".join(parts)


def _build_line_preview(text: str) -> list[dict[str, Any]]:
    lines = text.splitlines()
    return [{"number": index, "text": line} for index, line in enumerate(lines, start=1)]


def build_file_preview(project_root: Path, relative_path: str) -> dict[str, Any]:
    """
    Build a read-only preview payload for a project file.
    Returns metadata, numbered lines, and error/warning when preview is blocked.
    """
    if not project_root.exists():
        return _empty_preview(error="Project path does not exist.", blocked=True)

    if not project_root.is_dir():
        return _empty_preview(error="Project path is not a directory.", blocked=True)

    try:
        resolved = resolve_safe_project_file(project_root, relative_path)
    except ValueError as exc:
        return _empty_preview(error=str(exc), blocked=True)

    rel_display = relative_path.replace("\\", "/").strip("/")

    try:
        if not resolved.exists():
            return _empty_preview(
                name=resolved.name,
                relative_path=rel_display,
                error="File not found.",
                blocked=True,
            )
    except OSError as exc:
        return _empty_preview(error=f"Unable to access file: {exc}", blocked=True)

    if resolved.is_dir():
        return _empty_preview(
            name=resolved.name,
            relative_path=rel_display,
            error="Directories cannot be previewed.",
            blocked=True,
        )

    if not resolved.is_file():
        return _empty_preview(
            name=resolved.name,
            relative_path=rel_display,
            error="Path is not a regular file.",
            blocked=True,
        )

    name = resolved.name
    extension = resolved.suffix.lower()

    try:
        stat = resolved.stat()
    except OSError as exc:
        return _empty_preview(
            name=name,
            relative_path=rel_display,
            error=f"Permission denied: {exc}",
            blocked=True,
        )

    size = stat.st_size
    modified_at = _format_mtime(resolved)

    base: dict[str, Any] = {
        "name": name,
        "relative_path": rel_display,
        "size": size,
        "modified_at": modified_at,
        "extension": extension,
        "is_text": False,
        "is_markdown": extension in {".md", ".markdown"},
        "line_count": 0,
        "lines": [],
        "rendered_markdown": "",
        "error": "",
        "warning": "",
        "blocked": False,
    }

    if is_protected_file(resolved):
        return {**base, "error": "Protected file — contents are not displayed.", "blocked": True}

    if not has_preview_extension(resolved):
        allowed = ", ".join(sorted(PREVIEW_EXTENSIONS))
        return {
            **base,
            "error": f"File type not allowed for preview. Allowed: {allowed}",
            "blocked": True,
        }

    if size > MAX_FILE_VIEWER_BYTES:
        limit_kb = MAX_FILE_VIEWER_BYTES // 1024
        return {
            **base,
            "error": f"File exceeds maximum preview size ({limit_kb} KB).",
            "blocked": True,
        }

    read_size = min(size, MAX_FILE_VIEWER_BYTES)
    try:
        with resolved.open("rb") as handle:
            raw = handle.read(read_size)
    except OSError as exc:
        return {**base, "error": f"Unable to read file: {exc}", "blocked": True}

    if is_binary_content(raw):
        return {**base, "error": "Binary files cannot be previewed.", "blocked": True}

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return {**base, "error": "File is not valid UTF-8 text.", "blocked": True}

    masked = mask_secrets(text)
    numbered_lines = _build_line_preview(masked)
    warning = "Secrets and tokens may be masked in the preview." if masked != text else ""

    result = {
        **base,
        "is_text": True,
        "line_count": len(numbered_lines),
        "lines": numbered_lines,
        "warning": warning,
    }

    if result["is_markdown"]:
        result["rendered_markdown"] = _render_markdown_safe(masked)

    return result
