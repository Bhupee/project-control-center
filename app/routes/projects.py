"""Project registration routes — metadata only."""

from __future__ import annotations

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.registry import (
    create_project,
    get_project_by_slug,
    list_project_types,
    load_all_projects,
    load_registry,
    update_project_metadata,
)

bp = Blueprint("projects", __name__)

FORBIDDEN_LABELS = ("delete", "remove", "rename", "move", "clone", "archive", "edit project")


@bp.route("/projects/add", methods=["GET", "POST"])
def add_project():
    projects = load_registry()
    project_types = list_project_types(load_all_projects())

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        path = (request.form.get("path") or "").strip()
        project_type = (request.form.get("project_type") or "General").strip()
        description = (request.form.get("description") or "").strip()
        tags_raw = (request.form.get("tags") or "").strip()

        if not name or not path:
            flash("Project name and path are required.", "error")
            return render_template(
                "add_project.html",
                projects=projects,
                project_types=project_types,
                form=request.form,
            )

        project = create_project(
            name=name,
            path=path,
            project_type=project_type,
            description=description,
            tags=tags_raw,
        )
        flash(f'Project registration "{project["name"]}" added.', "success")
        return redirect(url_for("dashboard.project_detail", project_id=project["id"]))

    return render_template(
        "add_project.html",
        projects=projects,
        project_types=project_types,
        form={},
    )


@bp.route("/projects/<project_id>/manage", methods=["GET", "POST"])
def manage_project(project_id: str):
    project = get_project_by_slug(project_id)
    if project is None:
        abort(404)

    projects = load_registry()
    project_types = list_project_types(load_all_projects())

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        project_type = (request.form.get("project_type") or "General").strip()
        description = (request.form.get("description") or "").strip()
        tags_raw = (request.form.get("tags") or "").strip()
        is_active = request.form.get("is_active") == "on"

        if not name:
            flash("Display name is required.", "error")
            return render_template(
                "manage_project.html",
                projects=projects,
                project=project,
                project_types=project_types,
                form=request.form,
            )

        updated = update_project_metadata(
            project_id,
            name=name,
            project_type=project_type,
            description=description,
            tags=tags_raw,
            is_active=is_active,
        )
        flash("Registration metadata updated.", "success")
        return redirect(url_for("projects.manage_project", project_id=updated["id"]))

    return render_template(
        "manage_project.html",
        projects=projects,
        project=project,
        project_types=project_types,
        form={
            "name": project["name"],
            "project_type": project["project_type"],
            "description": project["description"],
            "tags": ", ".join(project.get("tags") or []),
            "is_active": project.get("is_active", True),
        },
    )
