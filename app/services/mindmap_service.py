"""Generate Mermaid mindmap text from project metadata only."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.services.scanner_service import build_file_tree, scan_project
from app.services.security import is_path_inside_root, mask_secrets
from app.services.summary_service import generate_summary_for_project

DOC_FILENAMES = frozenset({
    "README.md",
    "readme.md",
    "TODO.md",
    "ROADMAP.md",
})


def sanitize_export_filename(project: dict[str, Any]) -> str:
    """Build a safe export basename from project slug or name."""
    slug = str(project.get("id") or project.get("slug") or "").strip()
    name = str(project.get("name") or "project").strip()
    base = slug if slug else name
    sanitized = re.sub(r"[^\w\-]+", "_", base.lower())
    sanitized = re.sub(r"_+", "_", sanitized).strip("_")
    return sanitized[:80] if sanitized else "project"


def _sanitize_mermaid_label(text: str, max_len: int = 64) -> str:
    """Mask secrets and strip characters that break Mermaid mindmap syntax."""
    masked = mask_secrets(str(text))
    cleaned = re.sub(r'[\[\]()"\#;]', "", masked)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if len(cleaned) > max_len:
        cleaned = cleaned[: max_len - 3] + "..."
    return cleaned or "unknown"


def _indent(level: int) -> str:
    return "  " * level


def get_top_level_folders(project_path: Path) -> list[str]:
    """Return top-level directory names from the metadata file tree."""
    tree_result = build_file_tree(project_path)
    tree = tree_result.get("tree")
    if not tree:
        return []
    return [
        child["name"]
        for child in tree.get("children", [])
        if child.get("type") == "directory"
    ]


def _detect_documentation_files(
    summary: dict[str, Any],
    top_folders: list[str],
    project_path: Path,
) -> list[str]:
    """Return documentation file paths from scan metadata only."""
    docs: list[str] = []
    seen: set[str] = set()

    for item in summary.get("important_files", []):
        name = item.get("name", "")
        if name in DOC_FILENAMES or name.lower() in {d.lower() for d in DOC_FILENAMES}:
            rel = item.get("relative_path", name)
            if rel not in seen:
                docs.append(rel)
                seen.add(rel)

    if summary.get("path_exists"):
        scan = scan_project(project_path)
        for item in scan.get("all_files", []):
            name = item.get("name", "")
            if name in DOC_FILENAMES or name.lower() in {d.lower() for d in DOC_FILENAMES}:
                rel = item.get("relative_path", name)
                if rel not in seen:
                    docs.append(rel)
                    seen.add(rel)

    if any(folder.lower() == "docs" for folder in top_folders):
        docs.append("docs/")
    return docs


def generate_mindmap_for_project(project: dict[str, Any]) -> dict[str, Any]:
    """Build Mermaid mindmap source and metadata from existing services."""
    summary = generate_summary_for_project(project)
    root = Path(project.get("path") or ".")
    path_exists = summary.get("path_exists", False)
    top_folders = get_top_level_folders(root) if path_exists else []
    doc_files = _detect_documentation_files(summary, top_folders, root) if path_exists else []
    marker_counts = summary.get("marker_counts", {})
    git = summary.get("git", {})

    lines = ["mindmap"]
    root_label = _sanitize_mermaid_label(summary.get("project_name", "Project"))
    lines.append(f"  root(({root_label}))")

    lines.append(f"{_indent(2)}Type")
    lines.append(f"{_indent(3)}{_sanitize_mermaid_label(summary.get('project_type', 'Unknown'))}")

    lines.append(f"{_indent(2)}Path status")
    lines.append(f"{_indent(3)}{_sanitize_mermaid_label(summary.get('path_status', 'unknown'))}")

    if not path_exists:
        return {
            "project_name": summary.get("project_name", ""),
            "path_exists": False,
            "path_status": summary.get("path_status", "missing"),
            "source": "\n".join(lines),
            "export_filename": sanitize_export_filename(project),
            "technologies": [],
            "important_files": [],
            "marker_counts": marker_counts,
            "git": git,
            "risk_indicators": [],
            "error": "Project path does not exist on disk.",
        }

    if summary.get("technologies"):
        lines.append(f"{_indent(2)}Technologies")
        for tech in summary["technologies"][:12]:
            lines.append(f"{_indent(3)}{_sanitize_mermaid_label(tech)}")

    if top_folders:
        lines.append(f"{_indent(2)}Top-level folders")
        for folder in top_folders[:15]:
            lines.append(f"{_indent(3)}{_sanitize_mermaid_label(folder)}")

    if summary.get("important_files"):
        lines.append(f"{_indent(2)}Important files")
        for item in summary["important_files"][:12]:
            lines.append(f"{_indent(3)}{_sanitize_mermaid_label(item.get('name', ''))}")

    if doc_files:
        lines.append(f"{_indent(2)}Documentation")
        for doc in doc_files[:8]:
            lines.append(f"{_indent(3)}{_sanitize_mermaid_label(doc)}")

    lines.append(f"{_indent(2)}Task markers")
    for marker in ("TODO", "FIXME", "BUG", "HACK", "NOTE"):
        count = marker_counts.get(marker, 0)
        lines.append(f"{_indent(3)}{marker} {count}")

    lines.append(f"{_indent(2)}Git")
    if git.get("is_git_repo"):
        branch = _sanitize_mermaid_label(git.get("branch") or "unknown")
        lines.append(f"{_indent(3)}Branch {branch}")
        state = "clean" if git.get("is_clean") else "dirty"
        lines.append(f"{_indent(3)}{state}")
    else:
        lines.append(f"{_indent(3)}Not a git repository")

    if summary.get("risk_indicators"):
        lines.append(f"{_indent(2)}Risk indicators")
        for risk in summary["risk_indicators"][:8]:
            lines.append(f"{_indent(3)}{_sanitize_mermaid_label(risk)}")

    source = "\n".join(lines)

    return {
        "project_name": summary.get("project_name", ""),
        "path_exists": path_exists,
        "path_status": summary.get("path_status", ""),
        "source": source,
        "export_filename": sanitize_export_filename(project),
        "technologies": summary.get("technologies", []),
        "important_files": summary.get("important_files", []),
        "marker_counts": marker_counts,
        "git": git,
        "risk_indicators": summary.get("risk_indicators", []),
        "error": "",
    }


def export_mindmap_to_file(
    project: dict[str, Any],
    source: str,
    *,
    export_dir: Path | None = None,
) -> Path:
    """Write mindmap source to data/exports/mindmaps/ only."""
    from app import config

    target_dir = (export_dir or config.MINDMAP_EXPORT_DIR).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)

    filename = sanitize_export_filename(project) + ".mmd"
    filename = Path(filename).name
    if filename in (".", "..") or "/" in filename or "\\" in filename:
        raise ValueError("Invalid export filename")

    export_path = (target_dir / filename).resolve()
    if not is_path_inside_root(export_path, target_dir):
        raise ValueError("Export path must stay inside export directory")

    export_path.write_text(source, encoding="utf-8")
    return export_path
