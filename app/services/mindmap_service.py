"""Mermaid mindmap generation service."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.config import EXPORTS_DIR
from app.services.summary_service import generate_summary
from app.services.scanner_service import scan_project


def _sanitize_mermaid_label(text: str) -> str:
    return re.sub(r"[^\w\s\-/\.]", "", text)[:60]


def generate_mindmap(
    project_path: str,
    project_name: str,
    project_type: str,
    ignored_folders: list[str],
    allowed_extensions: list[str],
    protected_patterns: list[str] | None = None,
    project_id: int = 0,
) -> str:
    summary = generate_summary(
        project_path, project_name, project_type,
        ignored_folders, allowed_extensions, protected_patterns, project_id,
    )
    scan = scan_project(project_path, ignored_folders, protected_patterns)
    git = summary.get("git", {})

    lines = ["mindmap", f"  root(({_sanitize_mermaid_label(project_name)}))"]

    lines.append(f"    Type")
    lines.append(f"      {_sanitize_mermaid_label(project_type)}")

    if summary.get("technologies"):
        lines.append("    Technologies")
        for tech in summary["technologies"][:8]:
            lines.append(f"      {_sanitize_mermaid_label(tech)}")

    if scan.get("important_files"):
        lines.append("    Important Files")
        for f in scan["important_files"][:10]:
            lines.append(f"      {_sanitize_mermaid_label(f['name'])}")

    tree = scan.get("tree")
    if tree and tree.get("children"):
        lines.append("    Main Folders")
        for child in tree["children"]:
            if child.get("type") == "dir":
                lines.append(f"      {_sanitize_mermaid_label(child['name'])}")

    lines.append("    Tasks")
    lines.append(f"      TODO {summary.get('todo_count', 0)}")
    lines.append(f"      FIXME {summary.get('fixme_count', 0)}")
    lines.append(f"      BUG {summary.get('bug_count', 0)}")

    if git.get("is_git_repo"):
        lines.append("    Git")
        lines.append(f"      Branch {_sanitize_mermaid_label(git.get('branch') or 'unknown')}")
        status = "Clean" if git.get("is_clean") else "Dirty"
        lines.append(f"      {status}")

    docs = [f for f in scan.get("important_files", []) if f["name"].endswith(".md")]
    if docs:
        lines.append("    Documentation")
        for d in docs[:5]:
            lines.append(f"      {_sanitize_mermaid_label(d['name'])}")

    if summary.get("risk_indicators"):
        lines.append("    Risks")
        for risk in summary["risk_indicators"][:5]:
            lines.append(f"      {_sanitize_mermaid_label(risk)}")

    return "\n".join(lines)


def export_mindmap(mindmap: str, project_name: str) -> Path:
    """Save mindmap to data/exports/mindmaps/."""
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = re.sub(r"[^\w\-]", "-", project_name.lower()).strip("-")
    path = EXPORTS_DIR / f"{safe_name}.mmd"
    path.write_text(mindmap, encoding="utf-8")
    return path
