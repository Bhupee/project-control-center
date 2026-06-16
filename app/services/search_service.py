"""Global and project-level search across projects, files, and tasks."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from app.config import MAX_FILE_PREVIEW_BYTES
from app.services.file_utils import (
    is_binary_content,
    is_ignored_folder,
    is_protected_file,
    read_text_preview,
    should_skip_file,
)
from app.services.security import is_path_inside_root, mask_secrets
from app.services.task_extraction import extract_tasks_from_directory

MAX_SEARCH_RESULTS = 200
SNIPPET_MAX_LEN = 120
RESULT_TYPES = frozenset({"project", "filename", "file_content", "task"})


@dataclass
class SearchResult:
    result_type: str
    project_id: str
    project_name: str
    project_type: str
    file_path: str | None = None
    line_number: int | None = None
    snippet: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _project_type(project: dict[str, Any]) -> str:
    return project.get("project_type") or project.get("language", "Unknown")


def make_snippet(line: str, query: str, max_len: int = SNIPPET_MAX_LEN) -> str:
    """Build a short, masked snippet around the query match."""
    text = line.strip()
    if not text:
        return ""
    needle = query.lower()
    idx = text.lower().find(needle)
    if idx == -1:
        snippet = text[:max_len]
    else:
        start = max(0, idx - 30)
        end = min(len(text), idx + len(query) + 30)
        snippet = text[start:end]
        if start > 0:
            snippet = "…" + snippet
        if end < len(text):
            snippet = snippet + "…"
    return mask_secrets(snippet[:max_len])


def search_project_names(
    projects: list[dict[str, Any]],
    query: str,
) -> list[SearchResult]:
    """Match project name, description, and tags."""
    needle = query.lower()
    results: list[SearchResult] = []
    for project in projects:
        tags = " ".join(project.get("tags") or [])
        haystack = f"{project.get('name', '')} {project.get('description', '')} {tags}".lower()
        if needle not in haystack:
            continue
        snippet_source = project.get("name", "")
        description = project.get("description") or ""
        if needle in description.lower():
            snippet_source = description
        results.append(
            SearchResult(
                result_type="project",
                project_id=project["id"],
                project_name=project["name"],
                project_type=_project_type(project),
                snippet=make_snippet(snippet_source, query),
            )
        )
    return results


def search_filenames(
    root: Path,
    project: dict[str, Any],
    query: str,
) -> list[SearchResult]:
    """Match file and directory names under a project root."""
    if not root.exists() or not root.is_dir():
        return []

    try:
        resolved_root = root.resolve()
    except OSError:
        return []

    needle = query.lower()
    results: list[SearchResult] = []

    for dirpath, dirnames, filenames in root.walk():
        dirnames[:] = [d for d in dirnames if not is_ignored_folder(d)]

        current = Path(dirpath)
        if not is_path_inside_root(current, resolved_root):
            continue

        for name in filenames:
            if name.startswith("."):
                continue
            file_path = current / name
            if not is_path_inside_root(file_path, resolved_root):
                continue
            if is_protected_file(file_path):
                continue
            if needle not in name.lower():
                continue
            rel_path = file_path.relative_to(resolved_root).as_posix()
            results.append(
                SearchResult(
                    result_type="filename",
                    project_id=project["id"],
                    project_name=project["name"],
                    project_type=_project_type(project),
                    file_path=rel_path,
                    snippet=make_snippet(name, query),
                )
            )

    return results


def search_file_contents(
    root: Path,
    project: dict[str, Any],
    query: str,
) -> list[SearchResult]:
    """Search safe text file contents for a query string."""
    if not root.exists() or not root.is_dir():
        return []

    try:
        resolved_root = root.resolve()
    except OSError:
        return []

    needle = query.lower()
    results: list[SearchResult] = []

    for dirpath, dirnames, filenames in root.walk():
        dirnames[:] = [d for d in dirnames if not is_ignored_folder(d)]

        current = Path(dirpath)
        if not is_path_inside_root(current, resolved_root):
            continue

        for name in filenames:
            if name.startswith("."):
                continue
            file_path = current / name
            if not is_path_inside_root(file_path, resolved_root):
                continue
            if is_protected_file(file_path):
                continue

            try:
                stat = file_path.stat()
            except OSError:
                continue
            if should_skip_file(file_path, stat.st_size):
                continue

            content = read_text_preview(file_path)
            if content is None:
                continue

            rel_path = file_path.relative_to(resolved_root).as_posix()
            for line_no, line in enumerate(content.splitlines(), start=1):
                if needle in line.lower():
                    results.append(
                        SearchResult(
                            result_type="file_content",
                            project_id=project["id"],
                            project_name=project["name"],
                            project_type=_project_type(project),
                            file_path=rel_path,
                            line_number=line_no,
                            snippet=make_snippet(line, query),
                        )
                    )
                    break

    return results


def search_tasks(
    root: Path,
    project: dict[str, Any],
    query: str,
) -> list[SearchResult]:
    """Search extracted task marker text."""
    if not root.exists() or not root.is_dir():
        return []

    needle = query.lower()
    tasks = extract_tasks_from_directory(
        root,
        project_id=project["id"],
        project_name=project["name"],
        project_type=_project_type(project),
    )
    results: list[SearchResult] = []
    for task in tasks:
        searchable = f"{task.marker} {task.text} {task.file_path}".lower()
        if needle not in searchable:
            continue
        results.append(
            SearchResult(
                result_type="task",
                project_id=project["id"],
                project_name=project["name"],
                project_type=_project_type(project),
                file_path=task.file_path,
                line_number=task.line,
                snippet=make_snippet(f"{task.marker}: {task.text}", query),
            )
        )
    return results


def _append_until_limit(
    results: list[SearchResult],
    new_items: list[SearchResult],
) -> bool:
    """Extend results up to MAX_SEARCH_RESULTS. Return True if truncated."""
    remaining = MAX_SEARCH_RESULTS - len(results)
    if remaining <= 0:
        return True
    if len(new_items) > remaining:
        results.extend(new_items[:remaining])
        return True
    results.extend(new_items)
    return False


def search_projects(
    projects: list[dict[str, Any]],
    query: str,
    *,
    project_id: str | None = None,
    project_type: str | None = None,
    result_type: str | None = None,
) -> tuple[list[SearchResult], bool]:
    """
    Run read-only search across registered projects.
    Returns (results, truncated).
    """
    if not query or not query.strip():
        return [], False

    q = query.strip()
    results: list[SearchResult] = []
    truncated = False

    filtered = projects
    if project_id:
        filtered = [p for p in filtered if p.get("id") == project_id]
    if project_type:
        filtered = [p for p in filtered if _project_type(p) == project_type]

    types_to_run = {result_type} if result_type in RESULT_TYPES else set(RESULT_TYPES)

    if "project" in types_to_run:
        truncated = _append_until_limit(results, search_project_names(filtered, q)) or truncated
        if truncated:
            return results[:MAX_SEARCH_RESULTS], True

    for project in filtered:
        path_str = project.get("path")
        if not path_str:
            continue
        root = Path(path_str)
        if not root.exists() or not root.is_dir():
            continue

        if "filename" in types_to_run:
            truncated = _append_until_limit(results, search_filenames(root, project, q)) or truncated
            if truncated:
                return results[:MAX_SEARCH_RESULTS], True

        if "file_content" in types_to_run:
            truncated = (
                _append_until_limit(results, search_file_contents(root, project, q)) or truncated
            )
            if truncated:
                return results[:MAX_SEARCH_RESULTS], True

        if "task" in types_to_run:
            truncated = _append_until_limit(results, search_tasks(root, project, q)) or truncated
            if truncated:
                return results[:MAX_SEARCH_RESULTS], True

    return results, truncated
