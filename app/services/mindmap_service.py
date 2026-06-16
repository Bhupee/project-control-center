"""Mermaid mindmap generation service."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.config import EXPORTS_DIR
from app.services.scanner_service import scan_directory
from app.services.summary_service import build_summary


def _safe_label(text: str) -> str:
    """Strip characters that break Mermaid labels."""
    text = re.sub(r'[()"\[\]{}|#]', "", text)
    return text.strip()[:60]


def generate_mindmap(
    project_id: int,
    project_name: str,
    project_path: Path,
    project_type: str,
    ignored_folders: list[str] | None = None,
) -> str:
    """Generate a Mermaid mindmap string for the given project."""
    summary = build_summary(project_id, project_name, project_path, project_type, ignored_folders)

    safe_name = _safe_label(project_name)
    lines: list[str] = [f"mindmap", f"  root(({safe_name}))"]

    # Type node
    if project_type and project_type != "General":
        lines.append(f"    Type: {_safe_label(project_type)}")

    # Technologies
    if summary["technologies"]:
        lines.append("    Technologies")
        for tech in summary["technologies"][:8]:
            lines.append(f"      {_safe_label(tech)}")

    # Important files
    if summary["important_files"]:
        lines.append("    Key Files")
        for f in summary["important_files"][:8]:
            lines.append(f"      {_safe_label(Path(f).name)}")

    # Top-level folders from tree
    if summary.get("exists"):
        scan = scan_directory(project_path, ignored_folders)
        top_dirs = [
            c for c in scan["tree"].get("children", [])
            if c.get("is_dir")
        ]
        if top_dirs:
            lines.append("    Folders")
            for d in top_dirs[:8]:
                lines.append(f"      {_safe_label(d['name'])}")

    # Task counts
    total_tasks = summary["todo_count"] + summary["fixme_count"] + summary["bug_count"]
    if total_tasks > 0:
        lines.append("    Tasks")
        if summary["todo_count"]:
            lines.append(f"      TODO: {summary['todo_count']}")
        if summary["fixme_count"]:
            lines.append(f"      FIXME: {summary['fixme_count']}")
        if summary["bug_count"]:
            lines.append(f"      BUG: {summary['bug_count']}")

    # Risk indicators
    if summary["risk_indicators"]:
        lines.append("    Risks")
        for risk in summary["risk_indicators"][:5]:
            lines.append(f"      {_safe_label(risk)}")

    # Stats
    lines.append("    Stats")
    lines.append(f"      Files: {summary['file_count']}")
    lines.append(f"      Folders: {summary['folder_count']}")
    if summary["loc_estimate"]:
        lines.append(f"      LOC: ~{summary['loc_estimate']:,}")

    return "\n".join(lines)


def save_mindmap(project_name: str, content: str) -> Path:
    """Save mindmap content to data/exports/mindmaps/ and return the path."""
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    safe = re.sub(r"[^\w\-]", "-", project_name.lower()).strip("-")
    out_path = EXPORTS_DIR / f"{safe}.mmd"
    out_path.write_text(content, encoding="utf-8")
    return out_path
