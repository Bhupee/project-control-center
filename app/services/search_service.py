"""Search service — filename, content, and task search across projects."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import ALLOWED_TEXT_EXTENSIONS, DEFAULT_IGNORED_FOLDERS
from app.security import is_protected_file

_MAX_CONTENT_FILE_BYTES = 500_000  # 500 KB
_MAX_RESULTS = 200


def search_projects(
    projects: list[dict[str, Any]],
    query: str,
    search_filenames: bool = True,
    search_contents: bool = True,
    ignored_folders: list[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Search across all *projects* for *query*.

    Each project dict must have keys: id, name, path.
    Returns a list of match dicts.
    """
    if not query or not query.strip():
        return []

    q = query.strip().lower()
    if ignored_folders is None:
        ignored_folders = DEFAULT_IGNORED_FOLDERS
    ignored_set = set(ignored_folders)

    results: list[dict[str, Any]] = []

    for proj in projects:
        proj_path = Path(proj["path"])
        if not proj_path.exists():
            continue

        proj_results = _search_project(
            project_id=proj["id"],
            project_name=proj["name"],
            project_path=proj_path,
            query=q,
            search_filenames=search_filenames,
            search_contents=search_contents,
            ignored_set=ignored_set,
        )
        results.extend(proj_results)

        if len(results) >= _MAX_RESULTS:
            break

    return results[:_MAX_RESULTS]


def _search_project(
    project_id: int,
    project_name: str,
    project_path: Path,
    query: str,
    search_filenames: bool,
    search_contents: bool,
    ignored_set: set[str],
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []

    def walk(directory: Path, rel_base: str) -> None:
        try:
            entries = sorted(directory.iterdir(), key=lambda p: p.name.lower())
        except (PermissionError, OSError):
            return

        for entry in entries:
            name = entry.name
            rel = f"{rel_base}/{name}" if rel_base else name

            if entry.is_symlink():
                continue

            if entry.is_dir():
                if name in ignored_set or name.startswith("."):
                    continue
                walk(entry, rel)
                continue

            if is_protected_file(name):
                continue

            # Filename match
            if search_filenames and query in name.lower():
                results.append({
                    "project_id": project_id,
                    "project_name": project_name,
                    "match_type": "filename",
                    "file_path": rel,
                    "line_number": None,
                    "snippet": rel,
                })

            # Content match
            if search_contents and entry.suffix.lower() in ALLOWED_TEXT_EXTENSIONS:
                try:
                    if entry.stat().st_size > _MAX_CONTENT_FILE_BYTES:
                        continue
                    content = entry.read_text(encoding="utf-8", errors="replace")
                    for line_no, line in enumerate(content.splitlines(), start=1):
                        if query in line.lower():
                            results.append({
                                "project_id": project_id,
                                "project_name": project_name,
                                "match_type": "content",
                                "file_path": rel,
                                "line_number": line_no,
                                "snippet": line.strip()[:200],
                            })
                except (PermissionError, OSError):
                    pass

    walk(project_path, "")
    return results
