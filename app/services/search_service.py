"""Search across projects, filenames, and safe file contents."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.security import is_protected_file
from app.services.task_service import scan_project_tasks


def search_projects(
    projects: list[dict[str, Any]],
    query: str,
) -> list[dict[str, Any]]:
    q = query.lower()
    results = []
    for p in projects:
        haystack = f"{p.get('name', '')} {p.get('description', '')} {p.get('tags', '')}".lower()
        if q in haystack:
            results.append({"type": "project", "project": p["name"], "match": p["name"], "detail": p.get("path")})
    return results


def search_filenames(
    project_path: str,
    project_name: str,
    query: str,
    ignored_folders: list[str],
    protected_patterns: list[str] | None = None,
) -> list[dict[str, Any]]:
    root = Path(project_path)
    if not root.exists():
        return []

    q = query.lower()
    ignored = set(ignored_folders)
    results: list[dict[str, Any]] = []

    def walk(dir_path: Path, rel_base: str = "") -> None:
        try:
            entries = dir_path.iterdir()
        except OSError:
            return
        for entry in entries:
            if entry.name in ignored:
                continue
            rel = f"{rel_base}/{entry.name}" if rel_base else entry.name
            if entry.is_dir():
                walk(entry, rel)
            elif q in entry.name.lower():
                protected = is_protected_file(entry.name, protected_patterns)
                results.append({
                    "type": "filename",
                    "project": project_name,
                    "match": rel,
                    "detail": "protected" if protected else "file",
                    "protected": protected,
                })

    walk(root)
    return results


def search_file_contents(
    project_path: str,
    project_name: str,
    query: str,
    ignored_folders: list[str],
    allowed_extensions: list[str],
    protected_patterns: list[str] | None = None,
    max_size: int = 1_048_576,
) -> list[dict[str, Any]]:
    root = Path(project_path)
    if not root.exists():
        return []

    q = query.lower()
    ignored = set(ignored_folders)
    results: list[dict[str, Any]] = []

    def walk(dir_path: Path, rel_base: str = "") -> None:
        try:
            entries = dir_path.iterdir()
        except OSError:
            return
        for entry in entries:
            if entry.name in ignored:
                continue
            rel = f"{rel_base}/{entry.name}" if rel_base else entry.name
            if entry.is_dir():
                walk(entry, rel)
            elif entry.suffix.lower() in allowed_extensions:
                if is_protected_file(entry.name, protected_patterns):
                    continue
                try:
                    if entry.stat().st_size > max_size:
                        continue
                    for idx, line in enumerate(
                        entry.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1
                    ):
                        if q in line.lower():
                            results.append({
                                "type": "content",
                                "project": project_name,
                                "match": rel,
                                "detail": f"line {idx}: {line.strip()[:100]}",
                            })
                            break
                except OSError:
                    continue

    walk(root)
    return results


def global_search(
    projects: list[dict[str, Any]],
    query: str,
    ignored_folders: list[str],
    allowed_extensions: list[str],
    protected_patterns: list[str] | None = None,
    max_size: int = 1_048_576,
) -> list[dict[str, Any]]:
    if not query.strip():
        return []

    results: list[dict[str, Any]] = []
    results.extend(search_projects(projects, query))

    for p in projects:
        if not p.get("is_active", True):
            continue
        path = p.get("path", "")
        name = p.get("name", "")
        results.extend(search_filenames(path, name, query, ignored_folders, protected_patterns))
        results.extend(
            search_file_contents(path, name, query, ignored_folders, allowed_extensions, protected_patterns, max_size)
        )
        tasks = scan_project_tasks(
            path, p.get("id", 0), name, ignored_folders, allowed_extensions, protected_patterns
        )
        q = query.lower()
        for t in tasks:
            if q in t["text"].lower() or q in t["marker"].lower():
                results.append({
                    "type": "task",
                    "project": name,
                    "match": f"{t['marker']} in {t['file_path']}:{t['line_number']}",
                    "detail": t["text"],
                })

    return results[:200]
