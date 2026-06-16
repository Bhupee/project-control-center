"""FastAPI application entry point."""
from __future__ import annotations

import json
import json as _json
import re as _re
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import APP_DESCRIPTION, APP_TITLE, APP_VERSION, BASE_DIR, PROJECT_TYPES
from app.database import get_db, get_setting, init_db
from app.models import Project, Setting
from app.security import is_protected_file, safe_join
from app.services.file_service import get_file_info
from app.services.git_service import get_git_status
from app.services.mindmap_service import generate_mindmap, save_mindmap
from app.services.scanner_service import scan_directory
from app.services.search_service import search_projects
from app.services.summary_service import build_summary
from app.services.task_service import extract_tasks

# ── App setup ─────────────────────────────────────────────────────────────────

app = FastAPI(title=APP_TITLE, version=APP_VERSION, description=APP_DESCRIPTION)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")

templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))

# ── Custom template filters ───────────────────────────────────────────────────

def _filesizeformat(num: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if abs(num) < 1024.0:
            return f"{num:.0f} {unit}"
        num /= 1024.0
    return f"{num:.1f} TB"


def _from_json(value: str) -> Any:
    try:
        return _json.loads(value)
    except Exception:
        return []


def _markdown_filter(text: str) -> str:
    """Convert markdown to HTML."""
    try:
        import markdown
        return markdown.markdown(text, extensions=["fenced_code", "tables"])
    except ImportError:
        escaped = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        return f"<pre>{escaped}</pre>"


def _timestamp_to_date(ts: float) -> str:
    from datetime import datetime
    try:
        return datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
    except Exception:
        return ""


def _urlencode_filter(s: str) -> str:
    import urllib.parse
    return urllib.parse.quote(str(s), safe="")


templates.env.filters["filesizeformat"] = _filesizeformat
templates.env.filters["from_json"] = _from_json
templates.env.filters["markdown"] = _markdown_filter
templates.env.filters["timestamp_to_date"] = _timestamp_to_date
templates.env.filters["urlencode"] = _urlencode_filter

# ── Startup ───────────────────────────────────────────────────────────────────


@app.on_event("startup")
def startup_event() -> None:
    init_db()


# ── Template helpers ──────────────────────────────────────────────────────────

def _get_ignored(db: Session) -> list[str]:
    raw = get_setting(db, "ignored_folders", "[]")
    try:
        return _json.loads(raw)
    except Exception:
        return []


def _get_app_title(db: Session) -> str:
    return get_setting(db, "app_title", APP_TITLE)


def _project_or_404(db: Session, project_id: int) -> Project:
    p = db.query(Project).filter(Project.id == project_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Project not found")
    return p


def _ctx(db: Session, **extra: Any) -> dict[str, Any]:
    """Build template context dict (without request — Starlette adds it automatically)."""
    return {"app_title": _get_app_title(db), **extra}


# ── Dashboard ─────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db)):
    projects = db.query(Project).filter(Project.is_active == True).order_by(Project.name).all()
    ignored = _get_ignored(db)

    cards = []
    for p in projects:
        path = Path(p.path)
        git = get_git_status(path)
        scan = scan_directory(path, ignored) if path.exists() else {
            "file_count": 0, "folder_count": 0
        }
        tasks = extract_tasks(p.id, p.name, path, ignored) if path.exists() else []
        todo_count = sum(1 for t in tasks if t["marker"] == "TODO")
        bug_count = sum(1 for t in tasks if t["marker"] in ("BUG", "FIXME"))

        cards.append({
            "project": p,
            "git": git,
            "file_count": scan.get("file_count", 0),
            "folder_count": scan.get("folder_count", 0),
            "todo_count": todo_count,
            "bug_count": bug_count,
            "path_exists": path.exists(),
        })

    return templates.TemplateResponse(
        request, "dashboard.html",
        _ctx(db, cards=cards, project_count=len(projects)),
    )


# ── Add project ───────────────────────────────────────────────────────────────

@app.get("/projects/add", response_class=HTMLResponse)
def add_project_form(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request, "add_project.html",
        _ctx(db, project_types=PROJECT_TYPES, error=None, form_data={}),
    )


@app.post("/projects/add")
def add_project_submit(
    request: Request,
    name: str = Form(...),
    path: str = Form(...),
    project_type: str = Form("General"),
    description: str = Form(""),
    tags: str = Form(""),
    db: Session = Depends(get_db),
):
    error = None
    name = name.strip()
    path = path.strip()

    if not name:
        error = "Project name is required."
    elif not path:
        error = "Project path is required."

    if not error:
        existing = db.query(Project).filter(Project.name == name).first()
        if existing:
            error = f"A project named '{name}' already exists."

    if not error:
        p = Project(
            name=name,
            path=path,
            project_type=project_type,
            description=description,
            tags=tags,
        )
        db.add(p)
        db.commit()
        db.refresh(p)
        return RedirectResponse(url=f"/projects/{p.id}", status_code=303)

    return templates.TemplateResponse(
        request, "add_project.html",
        _ctx(
            db,
            project_types=PROJECT_TYPES,
            error=error,
            form_data={"name": name, "path": path, "project_type": project_type,
                       "description": description, "tags": tags},
        ),
        status_code=422,
    )


# ── Project detail ────────────────────────────────────────────────────────────

@app.get("/projects/{project_id}", response_class=HTMLResponse)
def project_detail(request: Request, project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    path = Path(p.path)
    ignored = _get_ignored(db)

    git = get_git_status(path)
    scan = scan_directory(path, ignored) if path.exists() else {
        "exists": False, "file_count": 0, "folder_count": 0,
        "important_files": [], "recent_files": [], "protected_files": [],
    }
    tasks = extract_tasks(p.id, p.name, path, ignored) if path.exists() else []
    todo_count = sum(1 for t in tasks if t["marker"] == "TODO")
    fixme_count = sum(1 for t in tasks if t["marker"] == "FIXME")
    bug_count = sum(1 for t in tasks if t["marker"] == "BUG")

    return templates.TemplateResponse(
        request, "project_detail.html",
        _ctx(
            db,
            project=p,
            git=git,
            scan=scan,
            todo_count=todo_count,
            fixme_count=fixme_count,
            bug_count=bug_count,
            task_total=len(tasks),
            path_exists=path.exists(),
        ),
    )


# ── Manage project metadata ───────────────────────────────────────────────────

@app.get("/projects/{project_id}/manage", response_class=HTMLResponse)
def manage_project_form(request: Request, project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    return templates.TemplateResponse(
        request, "manage_project.html",
        _ctx(db, project=p, project_types=PROJECT_TYPES, error=None, success=None),
    )


@app.post("/projects/{project_id}/manage")
def manage_project_submit(
    request: Request,
    project_id: int,
    name: str = Form(...),
    project_type: str = Form("General"),
    description: str = Form(""),
    tags: str = Form(""),
    is_active: str = Form(""),
    db: Session = Depends(get_db),
):
    p = _project_or_404(db, project_id)
    p.name = name.strip() or p.name
    p.project_type = project_type
    p.description = description
    p.tags = tags
    p.is_active = is_active == "on"
    p.updated_at = datetime.utcnow()
    db.commit()
    return RedirectResponse(url=f"/projects/{project_id}", status_code=303)


# ── Rescan ────────────────────────────────────────────────────────────────────

@app.post("/projects/{project_id}/rescan")
def rescan_project(project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    p.last_scanned_at = datetime.utcnow()
    db.commit()
    return RedirectResponse(url=f"/projects/{project_id}", status_code=303)


# ── File tree ─────────────────────────────────────────────────────────────────

@app.get("/projects/{project_id}/tree", response_class=HTMLResponse)
def file_tree(request: Request, project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    path = Path(p.path)
    ignored = _get_ignored(db)
    scan = scan_directory(path, ignored)

    return templates.TemplateResponse(
        request, "file_tree.html",
        _ctx(db, project=p, scan=scan, path_exists=path.exists()),
    )


# ── File viewer ───────────────────────────────────────────────────────────────

@app.get("/projects/{project_id}/file", response_class=HTMLResponse)
def file_viewer(
    request: Request,
    project_id: int,
    path: str = "",
    db: Session = Depends(get_db),
):
    p = _project_or_404(db, project_id)
    project_path = Path(p.path)

    max_bytes_str = get_setting(db, "max_preview_bytes", "1048576")
    try:
        max_bytes = int(max_bytes_str)
    except ValueError:
        max_bytes = 1048576

    file_info = get_file_info(project_path, path, max_bytes=max_bytes)

    return templates.TemplateResponse(
        request, "file_viewer.html",
        _ctx(db, project=p, file_info=file_info, rel_path=path),
    )


# ── Tasks (project-level) ─────────────────────────────────────────────────────

@app.get("/projects/{project_id}/tasks", response_class=HTMLResponse)
def project_tasks(
    request: Request,
    project_id: int,
    marker: str = "",
    priority: str = "",
    db: Session = Depends(get_db),
):
    p = _project_or_404(db, project_id)
    path = Path(p.path)
    ignored = _get_ignored(db)
    tasks = extract_tasks(p.id, p.name, path, ignored) if path.exists() else []

    if marker:
        tasks = [t for t in tasks if t["marker"] == marker.upper()]
    if priority:
        tasks = [t for t in tasks if t["priority"] == priority]

    return templates.TemplateResponse(
        request, "global_tasks.html",
        _ctx(
            db,
            tasks=tasks,
            project=p,
            all_projects=None,
            selected_project_id=project_id,
            selected_marker=marker,
            selected_priority=priority,
            selected_project_type="",
            search_query="",
            project_types=[],
            page_title=f"Tasks — {p.name}",
        ),
    )


# ── Global tasks ──────────────────────────────────────────────────────────────

@app.get("/tasks", response_class=HTMLResponse)
def global_tasks(
    request: Request,
    project_id: str = "",
    project_type: str = "",
    marker: str = "",
    priority: str = "",
    search: str = "",
    db: Session = Depends(get_db),
):
    projects = db.query(Project).filter(Project.is_active == True).all()
    ignored = _get_ignored(db)
    all_tasks: list[dict] = []

    pid_filter = int(project_id) if project_id.isdigit() else None

    for proj in projects:
        if pid_filter and proj.id != pid_filter:
            continue
        if project_type and proj.project_type != project_type:
            continue
        path = Path(proj.path)
        if path.exists():
            all_tasks.extend(extract_tasks(proj.id, proj.name, path, ignored))

    if marker:
        all_tasks = [t for t in all_tasks if t["marker"] == marker.upper()]
    if priority:
        all_tasks = [t for t in all_tasks if t["priority"] == priority]
    if search:
        sq = search.lower()
        all_tasks = [t for t in all_tasks if sq in t["text"].lower() or sq in t["file_path"].lower()]

    project_types = sorted({p.project_type for p in projects})

    return templates.TemplateResponse(
        request, "global_tasks.html",
        _ctx(
            db,
            tasks=all_tasks,
            project=None,
            all_projects=projects,
            selected_project_id=pid_filter,
            selected_project_type=project_type,
            selected_marker=marker,
            selected_priority=priority,
            search_query=search,
            project_types=project_types,
            page_title="Global Tasks",
        ),
    )


# ── Project summary ───────────────────────────────────────────────────────────

@app.get("/projects/{project_id}/summary", response_class=HTMLResponse)
def project_summary(request: Request, project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    path = Path(p.path)
    ignored = _get_ignored(db)
    summary = build_summary(p.id, p.name, path, p.project_type, ignored)

    return templates.TemplateResponse(
        request, "project_summary.html",
        _ctx(db, project=p, summary=summary),
    )


# ── Project mindmap ───────────────────────────────────────────────────────────

@app.get("/projects/{project_id}/mindmap", response_class=HTMLResponse)
def project_mindmap(request: Request, project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    path = Path(p.path)
    ignored = _get_ignored(db)
    mindmap_src = generate_mindmap(p.id, p.name, path, p.project_type, ignored)

    return templates.TemplateResponse(
        request, "project_mindmap.html",
        _ctx(db, project=p, mindmap_src=mindmap_src),
    )


@app.post("/projects/{project_id}/mindmap/export")
def export_mindmap(project_id: int, db: Session = Depends(get_db)):
    p = _project_or_404(db, project_id)
    path = Path(p.path)
    ignored = _get_ignored(db)
    mindmap_src = generate_mindmap(p.id, p.name, path, p.project_type, ignored)
    out_path = save_mindmap(p.name, mindmap_src)

    return PlainTextResponse(
        content=f"Mindmap exported to: {out_path}\n\n{mindmap_src}",
        headers={"Content-Disposition": f'attachment; filename="{out_path.name}"'},
        media_type="text/plain",
    )


# ── Search ────────────────────────────────────────────────────────────────────

@app.get("/search", response_class=HTMLResponse)
def search_page(
    request: Request,
    q: str = "",
    db: Session = Depends(get_db),
):
    results: list[dict] = []
    if q.strip():
        projects = db.query(Project).filter(Project.is_active == True).all()
        ignored = _get_ignored(db)
        proj_dicts = [{"id": p.id, "name": p.name, "path": p.path} for p in projects]
        results = search_projects(proj_dicts, q, ignored_folders=ignored)

    return templates.TemplateResponse(
        request, "search.html",
        _ctx(db, query=q, results=results),
    )


# ── Settings ──────────────────────────────────────────────────────────────────

@app.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Session = Depends(get_db)):
    settings = {s.key: s.value for s in db.query(Setting).all()}
    return templates.TemplateResponse(
        request, "settings.html",
        _ctx(db, settings=settings, success=None),
    )


@app.post("/settings")
def settings_save(
    request: Request,
    app_title: str = Form(""),
    ignored_folders: str = Form(""),
    protected_patterns: str = Form(""),
    max_preview_bytes: str = Form("1048576"),
    allowed_text_extensions: str = Form(""),
    db: Session = Depends(get_db),
):
    def _upsert(key: str, value: str) -> None:
        s = db.query(Setting).filter(Setting.key == key).first()
        if s:
            s.value = value
        else:
            db.add(Setting(key=key, value=value))

    if app_title.strip():
        _upsert("app_title", app_title.strip())

    if ignored_folders.strip():
        folders = [f.strip() for f in ignored_folders.splitlines() if f.strip()]
        _upsert("ignored_folders", _json.dumps(folders))

    if protected_patterns.strip():
        patterns = [f.strip() for f in protected_patterns.splitlines() if f.strip()]
        _upsert("protected_patterns", _json.dumps(patterns))

    try:
        mb = int(max_preview_bytes)
        _upsert("max_preview_bytes", str(mb))
    except ValueError:
        pass

    db.commit()

    settings = {s.key: s.value for s in db.query(Setting).all()}
    return templates.TemplateResponse(
        request, "settings.html",
        _ctx(db, settings=settings, success="Settings saved successfully."),
    )


# ── Error handlers ────────────────────────────────────────────────────────────

@app.exception_handler(404)
def not_found_handler(request: Request, exc: HTTPException):
    db = next(get_db())
    return templates.TemplateResponse(
        request, "error.html",
        _ctx(db, status_code=404, message="Page not found."),
        status_code=404,
    )


@app.exception_handler(500)
def server_error_handler(request: Request, exc: Exception):
    db = next(get_db())
    return templates.TemplateResponse(
        request, "error.html",
        _ctx(db, status_code=500, message="Internal server error."),
        status_code=500,
    )
