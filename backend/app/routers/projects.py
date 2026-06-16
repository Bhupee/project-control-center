"""Project registry API routes.

Phase 1 endpoints:
  GET    /api/projects              — list all projects
  POST   /api/projects              — register a new project
  GET    /api/projects/{id}         — project detail
  DELETE /api/projects/{id}         — remove a project
  GET    /api/projects/{id}/tree    — scan and return file tree
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Project
from ..schemas import FileViewResponse, ProjectCreate, ProjectOut, TreeNode, TreeResponse, TreeStats
from ..security import limiter
from ..services.file_viewer import read_file_safe
from ..services.scanner import compute_tree_stats, scan_tree
from ..services.seed import SAMPLE_TREES

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _slugify(name: str) -> str:
    """Convert a project name to a URL-safe id."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


# ── List ───────────────────────────────────────────────────────────────────────

@router.get("", response_model=list[ProjectOut], summary="List all registered projects")
def list_projects(db: Session = Depends(get_db)) -> list[ProjectOut]:
    projects = db.query(Project).order_by(Project.registered.desc(), Project.name).all()
    return [ProjectOut.model_validate(p) for p in projects]


# ── Create ─────────────────────────────────────────────────────────────────────

@router.post(
    "",
    response_model=ProjectOut,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new project",
)
@limiter.limit("30/minute")
def create_project(
    request: Request,
    body: ProjectCreate,
    db: Session = Depends(get_db),
) -> ProjectOut:
    project_id = _slugify(body.name)
    if db.get(Project, project_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"A project with id '{project_id}' already exists.",
        )

    project = Project(
        id=project_id,
        name=body.name,
        path=body.path,
        language=body.language or "Unknown",
        description=body.description or "",
        tags=body.tags or [],
        registered=date.today(),
        is_sample=False,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return ProjectOut.model_validate(project)


# ── Read ───────────────────────────────────────────────────────────────────────

@router.get("/{project_id}", response_model=ProjectOut, summary="Get a project by id")
def get_project(project_id: str, db: Session = Depends(get_db)) -> ProjectOut:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    return ProjectOut.model_validate(project)


# ── Delete ─────────────────────────────────────────────────────────────────────

@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a project from the registry",
)
@limiter.limit("30/minute")
def delete_project(
    request: Request,
    project_id: str,
    db: Session = Depends(get_db),
) -> None:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    db.delete(project)
    db.commit()


# ── File tree ──────────────────────────────────────────────────────────────────

@router.get(
    "/{project_id}/tree",
    response_model=TreeResponse,
    summary="Scan and return the project's file tree",
)
def get_project_tree(project_id: str, db: Session = Depends(get_db)) -> TreeResponse:
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    root = Path(project.path)

    # ── Real filesystem scan ──────────────────────────────────────────────────
    if root.exists() and root.is_dir():
        tree_dict = scan_tree(root)
        if tree_dict is not None:
            stats = compute_tree_stats(tree_dict)
            return TreeResponse(
                source="filesystem",
                tree=TreeNode.model_validate(tree_dict),
                stats=TreeStats(**stats),
            )

    # ── Sample fixture fallback ───────────────────────────────────────────────
    sample = SAMPLE_TREES.get(project_id)
    if sample is not None:
        stats = compute_tree_stats(sample)
        return TreeResponse(
            source="sample",
            tree=TreeNode.model_validate(sample),
            stats=TreeStats(**stats),
        )

    # ── Empty fallback ────────────────────────────────────────────────────────
    empty: dict = {"name": root.name or project.name, "type": "dir", "children": []}
    return TreeResponse(
        source="empty",
        tree=TreeNode.model_validate(empty),
        stats=TreeStats(total_files=0, total_dirs=0, total_size_bytes=0),
    )


# ── File viewer ────────────────────────────────────────────────────────────────

@router.get(
    "/{project_id}/file",
    response_model=FileViewResponse,
    summary="Secure read-only file preview",
)
def view_file(
    project_id: str,
    path: str = Query(..., description="Relative file path within the project root"),
    db: Session = Depends(get_db),
) -> FileViewResponse:
    """Return metadata and (for safe text files) content of a single file.

    Security guarantees:
    - Path traversal attacks are blocked at resolve time.
    - Protected filenames (``*.key``, ``.env``, etc.) return metadata only.
    - Binary files are detected and blocked.
    - Files larger than ``file_max_preview_bytes`` return a ``too_large`` error.
    - Symlinks that escape the project root are blocked.
    """
    project = db.get(Project, project_id)
    if project is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    root = Path(project.path)
    if not root.exists() or not root.is_dir():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project directory not found on disk (sample project or missing path)",
        )

    result = read_file_safe(root, path)
    return FileViewResponse(**result)
