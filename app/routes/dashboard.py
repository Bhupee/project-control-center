"""Dashboard and project detail routes."""

from __future__ import annotations

from flask import Blueprint, abort, render_template

from app.config import TASK_MARKERS
from app.registry import get_project, list_project_types, load_registry
from app.services.task_extraction import count_markers, extract_tasks_for_project

bp = Blueprint("dashboard", __name__)


def _collect_all_tasks():
    projects = load_registry()
    tasks = []
    for project in projects:
        tasks.extend(extract_tasks_for_project(project))
    return projects, tasks


def _dashboard_counts(tasks) -> dict[str, int]:
    counts = count_markers(tasks)
    return {
        "todo": counts.get("TODO", 0),
        "fixme": counts.get("FIXME", 0),
        "bug": counts.get("BUG", 0),
    }


@bp.route("/")
def dashboard():
    projects, tasks = _collect_all_tasks()
    counts = _dashboard_counts(tasks)
    return render_template(
        "dashboard.html",
        projects=projects,
        counts=counts,
        total_tasks=len(tasks),
    )


@bp.route("/projects/<project_id>")
def project_detail(project_id: str):
    projects = load_registry()
    project = get_project(projects, project_id)
    if project is None:
        abort(404)

    tasks = extract_tasks_for_project(project)
    counts = _dashboard_counts(tasks)
    return render_template(
        "project_detail.html",
        projects=projects,
        project=project,
        counts=counts,
        total_tasks=len(tasks),
        project_types=list_project_types(projects),
    )
