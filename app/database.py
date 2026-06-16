"""SQLite database engine, initialization, and legacy import."""

from __future__ import annotations

import json
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import DB_PATH, REGISTRY_FILE, SAMPLE_PROJECTS
from app.models import Base, Project, Setting

_engine = None
_SessionLocal = None
_current_db_path: Path | None = None


def get_db_path() -> Path:
    return _current_db_path or DB_PATH


def _make_engine(db_path: Path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )


def configure_database(db_path: Path | None = None) -> None:
    """Configure or reconfigure the SQLite engine (used by app factory and tests)."""
    global _engine, _SessionLocal, _current_db_path
    target = db_path or DB_PATH
    _current_db_path = target
    _engine = _make_engine(target)
    _SessionLocal = sessionmaker(bind=_engine, autocommit=False, autoflush=False)


def init_database() -> None:
    """Create tables if they do not exist."""
    if _engine is None:
        configure_database()
    Base.metadata.create_all(_engine)


@contextmanager
def get_session() -> Generator[Session, None, None]:
    if _SessionLocal is None:
        configure_database()
        init_database()
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def _parse_tags(raw: Any) -> str:
    if isinstance(raw, list):
        return json.dumps(raw)
    if isinstance(raw, str):
        return json.dumps([t.strip() for t in raw.split(",") if t.strip()])
    return "[]"


def _parse_date(value: Any) -> datetime:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str) and value:
        for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S"):
            try:
                return datetime.strptime(value, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
    return datetime.now(timezone.utc)


def count_projects(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(Project)) or 0


def import_registry_json(session: Session) -> int:
    """Import projects from legacy registry.json if present. Returns count imported."""
    if not REGISTRY_FILE.exists():
        return 0
    try:
        data = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return 0
    if not isinstance(data, list):
        return 0

    imported = 0
    for entry in data:
        if not isinstance(entry, dict):
            continue
        slug = str(entry.get("id") or "").strip()
        name = str(entry.get("name") or "").strip()
        path = str(entry.get("path") or "").strip()
        if not slug or not name or not path:
            continue
        if session.scalar(select(Project).where(Project.slug == slug)):
            continue
        session.add(
            Project(
                slug=slug,
                name=name,
                path=path,
                project_type=entry.get("project_type") or entry.get("language") or "General",
                description=entry.get("description") or "",
                tags=_parse_tags(entry.get("tags", [])),
                created_at=_parse_date(entry.get("registered")),
                is_active=True,
            )
        )
        imported += 1
    session.flush()
    return imported


def seed_sample_projects(session: Session) -> int:
    """Seed bundled demo projects when database is empty."""
    seeded = 0
    for entry in SAMPLE_PROJECTS:
        slug = entry["id"]
        if session.scalar(select(Project).where(Project.slug == slug)):
            continue
        session.add(
            Project(
                slug=slug,
                name=entry["name"],
                path=entry["path"],
                project_type=entry.get("project_type") or entry.get("language") or "General",
                description=entry.get("description") or "",
                tags=_parse_tags(entry.get("tags", [])),
                created_at=_parse_date(entry.get("registered")),
                is_active=True,
            )
        )
        seeded += 1
    session.flush()
    return seeded


def seed_default_settings(session: Session) -> None:
    defaults = {
        "registry_json_imported": "false",
        "app_title": "Project Control Center",
    }
    for key, value in defaults.items():
        if session.scalar(select(Setting).where(Setting.key == key)):
            continue
        session.add(Setting(key=key, value=value))


def bootstrap_database() -> None:
    """Initialize DB, import legacy registry once, or seed samples."""
    init_database()
    with get_session() as session:
        seed_default_settings(session)
        if count_projects(session) > 0:
            return
        imported = import_registry_json(session)
        if imported:
            setting = session.scalar(select(Setting).where(Setting.key == "registry_json_imported"))
            if setting:
                setting.value = "true"
            return
        seed_sample_projects(session)


def reset_database(db_path: Path | None = None) -> None:
    """Drop and recreate all tables (for docs/testing reset instructions)."""
    path = db_path or get_db_path()
    configure_database(path)
    Base.metadata.drop_all(_engine)
    Base.metadata.create_all(_engine)
