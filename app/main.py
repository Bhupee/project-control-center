"""FastAPI application entry point."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Form, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import BASE_DIR, PROJECT_TYPES
from app.database import get_db, get_json_setting, get_setting, init_db, set_setting
from app.models import Project, ScanCache
from app.schemas import ProjectCreate, ProjectUpdate, SettingsUpdate
from app.services.file_service import read_file_preview
from app.services.git_service import get_git_status
from app.services.mindmap_service import export_mindmap, generate_mindmap
from app.services.scanner_service import scan_project
from app.services.search_service import global_search
from app.services.summary_service import generate_summary
from app.services.task_service import scan_project_tasks

app = FastAPI(title="Project Control Center", version="2.0.0")
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def _app_settings(db: Session) -> dict[str, Any]:
    return {
        "app_title": get_setting(db, "app_title", "Project Control Center"),
        "ignored_folders": get_json_setting(db, "ignored_folders", []),
        "protected_patterns": get_json_setting(db, "protected_patterns", []),
        "max_preview_size": int(get_setting(db, "max_preview_size", "1048576")),
        "allowed_text_extensions": get_json_setting(db, "allowed_text_extensions", []),
    }


def _get_scan_cache(db: Session, project_id: int) -> dict[str, Any] | None:
    row = db.scalar(
        select(ScanCache)
        .where(ScanCache.project_id == project_id, ScanCache.scan_type == "full")
        .order_by(ScanCache.created_at.desc())
    )
    if row:
        try:
            return json.loads(row.data_json)
        except json.JSONDecodeError:
            return None
    return None


def _save_scan_cache(db: Session, project_id: int, data: dict[str, Any]) -> None:
    db.add(ScanCache(project_id=project_id, scan_type="full", data_json=json.dumps(data)))
    db.commit()


def _rescan_project(db: Session, project: Project, settings: dict[str, Any]) -> dict[str, Any]:
    scan = scan_project(
        project.path,
        settings["ignored_folders"],
        settings["protected_patterns"],
    )
    tasks = scan_project_tasks(
        project.path,
        project.id,
        project.name,
        settings["ignored_folders"],
        settings["allowed_text_extensions"],
        settings["protected_patterns"],
    )
    git = get_git_status(project.path)
    data = {"scan": scan, "tasks": tasks, "git": git}
    _save_scan_cache(db, project.id, data)
    project.last_scanned_at = datetime.now(timezone.utc)
    db.commit()
    return data


def _project_dashboard_row(db: Session, project: Project, settings: dict[str, Any]) -> dict[str, Any]:
    cached = _get_scan_cache(db, project.id)
    if not cached:
        cached = _rescan_project(db, project, settings)
    scan = cached.get("scan", {})
    git = cached.get("git", {})
    tasks = cached.get("tasks", [])
    bug_fixme = sum(1 for t in tasks if t["marker"] in ("BUG", "FIXME"))
    return {
        "id": project.id,
        "name": project.name,
        "project_type": project.project_type,
        "path": project.path,
        "last_scanned_at": project.last_scanned_at,
        "is_active": project.is_active,
        "path_exists": scan.get("path_exists", False),
        "path_error": scan.get("path_error"),
        "file_count": scan.get("file_count", 0),
        "folder_count": scan.get("folder_count", 0),
        "todo_count": sum(1 for t in tasks if t["marker"] == "TODO"),
        "bug_fixme_count": bug_fixme,
        "git_branch": git.get("branch"),
        "git_clean": git.get("is_clean", True),
        "is_git_repo": git.get("is_git_repo", False),
    }


def render_template(
    request: Request,
    name: str,
    context: dict[str, Any],
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(request, name, context, status_code=status_code)


@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    settings = _app_settings(db)
    projects = db.scalars(select(Project).where(Project.is_active == True).order_by(Project.name)).all()  # noqa: E712
    rows = [_project_dashboard_row(db, p, settings) for p in projects]
    all_projects = db.scalars(select(Project).order_by(Project.name)).all()
    return render_template(
        request,
        "dashboard.html",
        {"request": request, "projects": rows, "all_projects": all_projects, "settings": settings},
    )


@app.get("/projects/add", response_class=HTMLResponse)
def add_project_form(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    settings = _app_settings(db)
    return render_template(
        request,
        "add_project.html",
        {"request": request, "project_types": PROJECT_TYPES, "settings": settings, "warning": None},
    )


@app.post("/projects/add")
def add_project(
    request: Request,
    name: str = Form(...),
    path: str = Form(...),
    project_type: str = Form("General"),
    description: str = Form(""),
    tags: str = Form(""),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    settings = _app_settings(db)
    path_exists = Path(path).exists()
    project = Project(
        name=name.strip(),
        path=path.strip(),
        project_type=project_type,
        description=description.strip(),
        tags=tags.strip(),
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    if path_exists:
        _rescan_project(db, project, settings)
    return RedirectResponse(url=f"/projects/{project.id}", status_code=303)


@app.get("/projects/{project_id}/manage", response_class=HTMLResponse)
def manage_project_form(
    request: Request, project_id: int, db: Session = Depends(get_db)
) -> HTMLResponse:
    settings = _app_settings(db)
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    return render_template(
        request,
        "manage_project.html",
        {"request": request, "project": project, "project_types": PROJECT_TYPES, "settings": settings},
    )


@app.post("/projects/{project_id}/manage")
def manage_project(
    project_id: int,
    name: str = Form(...),
    project_type: str = Form("General"),
    description: str = Form(""),
    tags: str = Form(""),
    is_active: str = Form("false"),
    db: Session = Depends(get_db),
) -> RedirectResponse:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    project.name = name.strip()
    project.project_type = project_type
    project.description = description.strip()
    project.tags = tags.strip()
    project.is_active = is_active.lower() in ("true", "1", "on", "yes")
    project.updated_at = datetime.now(timezone.utc)
    db.commit()
    return RedirectResponse(url=f"/projects/{project_id}", status_code=303)


@app.get("/projects/{project_id}", response_class=HTMLResponse)
def project_detail(
    request: Request, project_id: int, db: Session = Depends(get_db)
) -> HTMLResponse:
    settings = _app_settings(db)
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    cached = _get_scan_cache(db, project.id) or _rescan_project(db, project, settings)
    scan = cached.get("scan", {})
    git = cached.get("git", {})
    tasks = cached.get("tasks", [])
    return render_template(
        request,
        "project_detail.html",
        {
            "request": request,
            "project": project,
            "scan": scan,
            "git": git,
            "tasks": tasks[:20],
            "task_summary": {
                "total": len(tasks),
                "todo": sum(1 for t in tasks if t["marker"] == "TODO"),
                "fixme": sum(1 for t in tasks if t["marker"] == "FIXME"),
                "bug": sum(1 for t in tasks if t["marker"] == "BUG"),
            },
            "settings": settings,
        },
    )


@app.post("/projects/{project_id}/rescan")
def rescan_project(project_id: int, db: Session = Depends(get_db)) -> RedirectResponse:
    settings = _app_settings(db)
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    _rescan_project(db, project, settings)
    return RedirectResponse(url=f"/projects/{project_id}", status_code=303)


@app.get("/projects/{project_id}/tree", response_class=HTMLResponse)
def file_tree(
    request: Request,
    project_id: int,
    filter_text: str = Query("", alias="q"),
    important_only: bool = Query(False),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    settings = _app_settings(db)
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    cached = _get_scan_cache(db, project.id) or _rescan_project(db, project, settings)
    scan = cached.get("scan", {})
    return render_template(
        request,
        "file_tree.html",
        {
            "request": request,
            "project": project,
            "tree": scan.get("tree"),
            "filter_text": filter_text,
            "important_only": important_only,
            "settings": settings,
        },
    )


@app.get("/projects/{project_id}/file", response_class=HTMLResponse)
def file_viewer(
    request: Request,
    project_id: int,
    path: str = Query(...),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    settings = _app_settings(db)
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    preview = read_file_preview(
        project.path,
        path,
        settings["allowed_text_extensions"],
        settings["max_preview_size"],
        settings["protected_patterns"],
    )
    return render_template(
        request,
        "file_viewer.html",
        {"request": request, "project": project, "preview": preview, "settings": settings},
    )


@app.get("/tasks", response_class=HTMLResponse)
def global_tasks(
    request: Request,
    project_id: str = Query(""),
    project_type: str = Query(""),
    marker: str = Query(""),
    priority: str = Query(""),
    q: str = Query(""),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    settings = _app_settings(db)
    projects = db.scalars(select(Project).where(Project.is_active == True).order_by(Project.name)).all()  # noqa: E712
    all_tasks: list[dict[str, Any]] = []
    for p in projects:
        cached = _get_scan_cache(db, p.id) or _rescan_project(db, p, settings)
        all_tasks.extend(cached.get("tasks", []))

    if project_id:
        all_tasks = [t for t in all_tasks if str(t.get("project_id")) == project_id]
    if project_type:
        proj_ids = {p.id for p in projects if p.project_type == project_type}
        all_tasks = [t for t in all_tasks if t.get("project_id") in proj_ids]
    if marker:
        all_tasks = [t for t in all_tasks if t.get("marker") == marker.upper()]
    if priority:
        all_tasks = [t for t in all_tasks if t.get("priority") == priority]
    if q:
        ql = q.lower()
        all_tasks = [t for t in all_tasks if ql in t.get("text", "").lower() or ql in t.get("file_path", "").lower()]

    return render_template(
        request,
        "global_tasks.html",
        {
            "request": request,
            "tasks": all_tasks,
            "projects": projects,
            "project_types": PROJECT_TYPES,
            "filters": {
                "project_id": project_id,
                "project_type": project_type,
                "marker": marker,
                "priority": priority,
                "q": q,
            },
            "settings": settings,
        },
    )


@app.get("/search", response_class=HTMLResponse)
def search_page(
    request: Request,
    q: str = Query(""),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    settings = _app_settings(db)
    projects = db.scalars(select(Project).where(Project.is_active == True)).all()  # noqa: E712
    proj_dicts = [
        {"id": p.id, "name": p.name, "path": p.path, "description": p.description, "tags": p.tags, "is_active": p.is_active}
        for p in projects
    ]
    results = global_search(
        proj_dicts, q, settings["ignored_folders"],
        settings["allowed_text_extensions"], settings["protected_patterns"],
        settings["max_preview_size"],
    ) if q else []
    return render_template(
        request,
        "search.html",
        {"request": request, "query": q, "results": results, "settings": settings},
    )


@app.get("/projects/{project_id}/summary", response_class=HTMLResponse)
def project_summary(
    request: Request, project_id: int, db: Session = Depends(get_db)
) -> HTMLResponse:
    settings = _app_settings(db)
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    summary = generate_summary(
        project.path, project.name, project.project_type,
        settings["ignored_folders"], settings["allowed_text_extensions"],
        settings["protected_patterns"], project.id,
    )
    return render_template(
        request,
        "project_summary.html",
        {"request": request, "project": project, "summary": summary, "settings": settings},
    )


@app.get("/projects/{project_id}/mindmap", response_class=HTMLResponse)
def project_mindmap(
    request: Request, project_id: int, db: Session = Depends(get_db)
) -> HTMLResponse:
    settings = _app_settings(db)
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    mindmap = generate_mindmap(
        project.path, project.name, project.project_type,
        settings["ignored_folders"], settings["allowed_text_extensions"],
        settings["protected_patterns"], project.id,
    )
    return render_template(
        request,
        "project_mindmap.html",
        {"request": request, "project": project, "mindmap": mindmap, "settings": settings},
    )


@app.post("/projects/{project_id}/mindmap/export")
def export_project_mindmap(project_id: int, db: Session = Depends(get_db)) -> RedirectResponse:
    settings = _app_settings(db)
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(404, "Project not found")
    mindmap = generate_mindmap(
        project.path, project.name, project.project_type,
        settings["ignored_folders"], settings["allowed_text_extensions"],
        settings["protected_patterns"], project.id,
    )
    export_mindmap(mindmap, project.name)
    return RedirectResponse(url=f"/projects/{project_id}/mindmap?exported=1", status_code=303)


@app.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Session = Depends(get_db)) -> HTMLResponse:
    settings = _app_settings(db)
    form_settings = {
        "app_title": settings["app_title"],
        "ignored_folders": "\n".join(settings["ignored_folders"]),
        "protected_patterns": "\n".join(settings["protected_patterns"]),
        "max_preview_size": settings["max_preview_size"],
        "allowed_text_extensions": "\n".join(settings["allowed_text_extensions"]),
    }
    return render_template(
        request,
        "settings.html",
        {"request": request, "form_settings": form_settings, "settings": settings, "saved": False},
    )


@app.post("/settings")
def save_settings(
    request: Request,
    app_title: str = Form(...),
    ignored_folders: str = Form(""),
    protected_patterns: str = Form(""),
    max_preview_size: int = Form(1048576),
    allowed_text_extensions: str = Form(""),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    set_setting(db, "app_title", app_title.strip())
    folders = [f.strip() for f in ignored_folders.splitlines() if f.strip()]
    patterns = [p.strip() for p in protected_patterns.splitlines() if p.strip()]
    extensions = [e.strip() for e in allowed_text_extensions.splitlines() if e.strip()]
    set_setting(db, "ignored_folders", json.dumps(folders))
    set_setting(db, "protected_patterns", json.dumps(patterns))
    set_setting(db, "max_preview_size", str(max_preview_size))
    set_setting(db, "allowed_text_extensions", json.dumps(extensions))
    settings = _app_settings(db)
    form_settings = {
        "app_title": app_title,
        "ignored_folders": ignored_folders,
        "protected_patterns": protected_patterns,
        "max_preview_size": max_preview_size,
        "allowed_text_extensions": allowed_text_extensions,
    }
    return render_template(
        request,
        "settings.html",
        {"request": request, "form_settings": form_settings, "settings": settings, "saved": True},
    )


@app.exception_handler(404)
async def not_found_handler(request: Request, exc: HTTPException) -> HTMLResponse:
    return render_template(
        request,
        "error.html",
        {"request": request, "status_code": 404, "message": "Page not found", "settings": {"app_title": "Project Control Center"}},
        status_code=404,
    )


@app.exception_handler(500)
async def server_error_handler(request: Request, exc: Exception) -> HTMLResponse:
    return render_template(
        request,
        "error.html",
        {"request": request, "status_code": 500, "message": "Internal server error", "settings": {"app_title": "Project Control Center"}},
        status_code=500,
    )
