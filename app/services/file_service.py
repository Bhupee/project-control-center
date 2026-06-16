"""Safe file reading and preview service."""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any

from app.security import is_binary_content, is_protected_file, mask_secrets, resolve_safe_path


def _simple_markdown_to_html(text: str) -> str:
    """Minimal markdown rendering for README preview."""
    lines = text.splitlines()
    out: list[str] = []
    in_code = False
    for line in lines:
        if line.strip().startswith("```"):
            in_code = not in_code
            out.append("<pre><code>" if in_code else "</code></pre>")
            continue
        if in_code:
            out.append(html.escape(line))
            continue
        if line.startswith("# "):
            out.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            out.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("### "):
            out.append(f"<h3>{html.escape(line[4:])}</h3>")
        elif line.strip().startswith("- "):
            out.append(f"<li>{html.escape(line.strip()[2:])}</li>")
        elif not line.strip():
            out.append("<br>")
        else:
            escaped = html.escape(line)
            escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
            out.append(f"<p>{escaped}</p>")
    return "\n".join(out)


def read_file_preview(
    project_root: str,
    relative_path: str,
    allowed_extensions: list[str],
    max_size: int,
    protected_patterns: list[str] | None = None,
) -> dict[str, Any]:
    """Read a safe text file for preview."""
    root = Path(project_root)
    result: dict[str, Any] = {
        "found": False,
        "relative_path": relative_path,
        "protected": False,
        "binary": False,
        "too_large": False,
        "content": None,
        "html_preview": None,
        "metadata": {},
        "error": None,
        "warning": None,
    }

    try:
        target = resolve_safe_path(root, relative_path)
    except ValueError as exc:
        result["error"] = str(exc)
        return result

    if not target.exists():
        result["error"] = "File not found"
        return result

    if target.is_dir():
        result["error"] = "Path is a directory, not a file"
        return result

    name = target.name
    ext = target.suffix.lower()
    result["metadata"] = {
        "name": name,
        "extension": ext,
        "size": 0,
        "modified_at": None,
    }

    try:
        stat = target.stat()
        result["metadata"]["size"] = stat.st_size
        from datetime import datetime, timezone
        result["metadata"]["modified_at"] = datetime.fromtimestamp(
            stat.st_mtime, tz=timezone.utc
        ).isoformat()
    except OSError as exc:
        result["error"] = f"Cannot read file metadata: {exc}"
        return result

    if is_protected_file(name, protected_patterns):
        result["protected"] = True
        result["warning"] = "Protected file hidden for safety"
        result["found"] = True
        return result

    if ext and ext not in allowed_extensions:
        result["error"] = f"File extension '{ext}' is not allowed for preview"
        result["found"] = True
        return result

    if stat.st_size > max_size:
        result["too_large"] = True
        result["warning"] = f"File too large to preview (max {max_size // 1024} KB)"
        result["found"] = True
        return result

    try:
        raw = target.read_bytes()
    except PermissionError:
        result["error"] = "Permission denied"
        return result
    except OSError as exc:
        result["error"] = str(exc)
        return result

    if is_binary_content(raw):
        result["binary"] = True
        result["warning"] = "Binary file cannot be previewed"
        result["found"] = True
        return result

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        result["binary"] = True
        result["warning"] = "File is not valid UTF-8 text"
        result["found"] = True
        return result

    result["found"] = True
    result["content"] = mask_secrets(text)
    if ext == ".md":
        result["html_preview"] = _simple_markdown_to_html(result["content"])
    return result
