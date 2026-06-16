"""Dashboard and project detail routes."""

from __future__ import annotations

from pathlib import Path

from flask import Blueprint, abort, render_template, request, send_file

from app.registry import get_project, list_project_types, load_registry
from app.services.git_service import get_git_status
from app.services.summary_service import generate_summary_for_project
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


def _git_status_for_project(project: dict) -> dict:
    return get_git_status(Path(project["path"]))


def _projects_with_git(projects: list[dict]) -> list[dict]:
    enriched = []
    for project in projects:
        enriched.append({**project, "git": _git_status_for_project(project)})
    return enriched


@bp.route("/")
def dashboard():
    projects, tasks = _collect_all_tasks()
    counts = _dashboard_counts(tasks)
    return render_template(
        "dashboard.html",
        projects=_projects_with_git(projects),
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
    git = _git_status_for_project(project)
    return render_template(
        "project_detail.html",
        projects=projects,
        project=project,
        git=git,
        counts=counts,
        total_tasks=len(tasks),
        project_types=list_project_types(projects),
    )


@bp.route("/projects/<project_id>/git")
def project_git(project_id: str):
    projects = load_registry()
    project = get_project(projects, project_id)
    if project is None:
        abort(404)

    git = _git_status_for_project(project)
    return render_template(
        "project_git.html",
        projects=projects,
        project=project,
        git=git,
    )


@bp.route("/projects/<project_id>/summary")
def project_summary(project_id: str):
    projects = load_registry()
    project = get_project(projects, project_id)
    if project is None:
        abort(404)

    summary = generate_summary_for_project(project)
    return render_template(
        "project_summary.html",
        projects=projects,
        project=project,
        summary=summary,
        project_types=list_project_types(projects),
    )


@bp.route("/projects/<project_id>/tree")
def project_tree(project_id: str):
    from app.services.scanner_service import build_file_tree

    projects = load_registry()
    project = get_project(projects, project_id)
    if project is None:
        abort(404)

    root = Path(project["path"])
    tree_result = build_file_tree(root)
    return render_template(
        "file_tree.html",
        projects=projects,
        project=project,
        tree_result=tree_result,
        tree=tree_result.get("tree"),
        stats=tree_result.get("stats", {}),
    )


@bp.route("/projects/<project_id>/file")
def project_file(project_id: str):
    from app.services.file_service import build_file_preview

    projects = load_registry()
    project = get_project(projects, project_id)
    if project is None:
        abort(404)

    relative_path = request.args.get("path", "")
    root = Path(project["path"])
    preview = build_file_preview(root, relative_path)

    return render_template(
        "file_viewer.html",
        projects=projects,
        project=project,
        preview=preview,
        relative_path=relative_path,
    )


@bp.route("/projects/<project_id>/mindmap")
def project_mindmap(project_id: str):
    from app.services.mindmap_service import generate_mindmap_for_project

    projects = load_registry()
    project = get_project(projects, project_id)
    if project is None:
        abort(404)

    mindmap = generate_mindmap_for_project(project)
    return render_template(
        "project_mindmap.html",
        projects=projects,
        project=project,
        mindmap=mindmap,
    )


@bp.route("/projects/<project_id>/mindmap/export")
def project_mindmap_export(project_id: str):
    from app.services.mindmap_service import export_mindmap_to_file, generate_mindmap_for_project

    projects = load_registry()
    project = get_project(projects, project_id)
    if project is None:
        abort(404)

    mindmap = generate_mindmap_for_project(project)
    export_path = export_mindmap_to_file(project, mindmap["source"])
    return send_file(
        export_path,
        as_attachment=True,
        download_name=export_path.name,
        mimetype="text/plain",
    )
