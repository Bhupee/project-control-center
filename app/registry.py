"""Project registration access layer backed by SQLite."""

from __future__ import annotations

import json
import re
from typing import Any

from sqlalchemy import select

from app.database import get_session
from app.models import Project


def slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "project"


def _tags_to_list(raw: str) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(t) for t in parsed]
    except json.JSONDecodeError:
        pass
    return [t.strip() for t in raw.split(",") if t.strip()]


def _tags_to_string(tags: list[str] | str) -> str:
    if isinstance(tags, str):
        return json.dumps([t.strip() for t in tags.split(",") if t.strip()])
    return json.dumps([str(t).strip() for t in tags if str(t).strip()])


def project_to_dict(project: Project) -> dict[str, Any]:
    """Convert a Project ORM row to the dict shape used by services and templates."""
    tags = _tags_to_list(project.tags)
    return {
        "id": project.slug,
        "db_id": project.id,
        "name": project.name,
        "path": project.path,
        "project_type": project.project_type,
        "language": project.project_type,
        "description": project.description,
        "tags": tags,
        "is_active": project.is_active,
        "created_at": project.created_at.isoformat() if project.created_at else None,
        "updated_at": project.updated_at.isoformat() if project.updated_at else None,
        "last_scanned_at": (
            project.last_scanned_at.isoformat() if project.last_scanned_at else None
        ),
        "registered": project.created_at.strftime("%Y-%m-%d") if project.created_at else "",
    }


def load_registry(*, active_only: bool = True) -> list[dict[str, Any]]:
    """Load registered projects from SQLite."""
    with get_session() as session:
        query = select(Project).order_by(Project.name)
        if active_only:
            query = query.where(Project.is_active.is_(True))
        rows = session.scalars(query).all()
        return [project_to_dict(row) for row in rows]


def load_all_projects() -> list[dict[str, Any]]:
    """Load all projects including inactive (for manage views)."""
    return load_registry(active_only=False)


def get_project_by_slug(slug: str) -> dict[str, Any] | None:
    with get_session() as session:
        row = session.scalar(select(Project).where(Project.slug == slug))
        return project_to_dict(row) if row else None


def get_project(projects: list[dict[str, Any]], project_id: str) -> dict[str, Any] | None:
    """Find a project dict by slug/id (backward-compatible helper)."""
    for project in projects:
        if project.get("id") == project_id:
            return project
    return get_project_by_slug(project_id)


def list_project_types(projects: list[dict[str, Any]] | None = None) -> list[str]:
    items = projects if projects is not None else load_registry(active_only=False)
    return sorted(
        {p.get("project_type") or p.get("language", "Unknown") for p in items}
    )


def _unique_slug(session, base: str) -> str:
    slug = base
    counter = 2
    while session.scalar(select(Project).where(Project.slug == slug)):
        slug = f"{base}-{counter}"
        counter += 1
    return slug


def create_project(
    *,
    name: str,
    path: str,
    project_type: str = "General",
    description: str = "",
    tags: list[str] | str | None = None,
) -> dict[str, Any]:
    """Register a new project (metadata only — does not touch the project folder)."""
    base_slug = slugify(name)
    with get_session() as session:
        slug = _unique_slug(session, base_slug)
        row = Project(
            slug=slug,
            name=name.strip(),
            path=path.strip(),
            project_type=project_type.strip() or "General",
            description=description.strip(),
            tags=_tags_to_string(tags or []),
            is_active=True,
        )
        session.add(row)
        session.flush()
        session.refresh(row)
        return project_to_dict(row)


def update_project_metadata(
    slug: str,
    *,
    name: str | None = None,
    project_type: str | None = None,
    description: str | None = None,
    tags: list[str] | str | None = None,
    is_active: bool | None = None,
) -> dict[str, Any] | None:
    """Update registration metadata only. Path and slug are not changed."""
    with get_session() as session:
        row = session.scalar(select(Project).where(Project.slug == slug))
        if row is None:
            return None
        if name is not None:
            row.name = name.strip()
        if project_type is not None:
            row.project_type = project_type.strip() or "General"
        if description is not None:
            row.description = description.strip()
        if tags is not None:
            row.tags = _tags_to_string(tags)
        if is_active is not None:
            row.is_active = is_active
        session.flush()
        session.refresh(row)
        return project_to_dict(row)
