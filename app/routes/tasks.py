"""Global and per-project task listing routes."""

from __future__ import annotations

from flask import Blueprint, abort, render_template, request

from app.config import TASK_MARKERS
from app.registry import get_project, list_project_types, load_registry
from app.services.task_extraction import extract_tasks_for_project, filter_tasks

bp = Blueprint("tasks", __name__)

PRIORITIES = ["High", "Medium", "Low", "Normal"]


def _parse_filters():
    return {
        "project_id": request.args.get("project") or None,
        "project_type": request.args.get("project_type") or None,
        "marker": request.args.get("marker") or None,
        "priority": request.args.get("priority") or None,
        "search": request.args.get("q") or None,
    }


@bp.route("/tasks")
def global_tasks():
    projects = load_registry()
    all_tasks = []
    for project in projects:
        all_tasks.extend(extract_tasks_for_project(project))

    filters = _parse_filters()
    tasks = filter_tasks(all_tasks, **filters)

    return render_template(
        "tasks.html",
        page_title="All Tasks",
        tasks=tasks,
        projects=projects,
        project_types=list_project_types(projects),
        markers=list(TASK_MARKERS),
        priorities=PRIORITIES,
        filters=filters,
        scope="global",
        project=None,
    )


@bp.route("/projects/<project_id>/tasks")
def project_tasks(project_id: str):
    projects = load_registry()
    project = get_project(projects, project_id)
    if project is None:
        abort(404)

    all_tasks = extract_tasks_for_project(project)
    filters = _parse_filters()
    tasks = filter_tasks(all_tasks, **filters)

    return render_template(
        "tasks.html",
        page_title=f"Tasks — {project['name']}",
        tasks=tasks,
        projects=projects,
        project_types=list_project_types(projects),
        markers=list(TASK_MARKERS),
        priorities=PRIORITIES,
        filters={**filters, "project_id": project_id},
        scope="project",
        project=project,
    )
