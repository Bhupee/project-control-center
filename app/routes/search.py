"""Global and per-project search routes."""

from __future__ import annotations

from flask import Blueprint, abort, render_template, request

from app.registry import get_project, list_project_types, load_registry
from app.services.search_service import RESULT_TYPES, search_projects

bp = Blueprint("search", __name__)

RESULT_TYPE_LABELS = {
    "project": "Project",
    "filename": "Filename",
    "file_content": "File content",
    "task": "Task",
}


def _parse_filters(default_project_id: str | None = None) -> dict:
    return {
        "query": (request.args.get("q") or "").strip(),
        "project_id": request.args.get("project") or default_project_id,
        "project_type": request.args.get("project_type") or None,
        "result_type": request.args.get("result_type") or None,
    }


def _render_search(
    *,
    page_title: str,
    scope: str,
    project=None,
    default_project_id: str | None = None,
):
    projects = load_registry()
    filters = _parse_filters(default_project_id)

    results = []
    truncated = False
    if filters["query"]:
        results, truncated = search_projects(
            projects,
            filters["query"],
            project_id=filters["project_id"],
            project_type=filters["project_type"],
            result_type=filters["result_type"],
        )

    return render_template(
        "search.html",
        page_title=page_title,
        projects=projects,
        project=project,
        project_types=list_project_types(projects),
        result_types=sorted(RESULT_TYPES),
        result_type_labels=RESULT_TYPE_LABELS,
        filters=filters,
        results=results,
        result_count=len(results),
        truncated=truncated,
        scope=scope,
    )


@bp.route("/search")
def global_search():
    return _render_search(page_title="Search", scope="global")


@bp.route("/projects/<project_id>/search")
def project_search(project_id: str):
    projects = load_registry()
    project = get_project(projects, project_id)
    if project is None:
        abort(404)
    return _render_search(
        page_title=f"Search — {project['name']}",
        scope="project",
        project=project,
        default_project_id=project_id,
    )
