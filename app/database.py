"""Database engine, session, and initialization."""

from __future__ import annotations

import json
from collections.abc import Generator

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

from app.config import (
    DATA_DIR,
    DB_PATH,
    DEFAULT_APP_TITLE,
    DEFAULT_IGNORED_FOLDERS,
    DEFAULT_MAX_PREVIEW_SIZE,
    DEFAULT_PROTECTED_PATTERNS,
    DEFAULT_TEXT_EXTENSIONS,
    EXPORTS_DIR,
    SAMPLE_PROJECT_SEEDS,
)
from app.models import Base, Project, Setting

engine = create_engine(f"sqlite:///{DB_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _ensure_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)


def _seed_settings(db: Session) -> None:
    defaults = {
        "app_title": DEFAULT_APP_TITLE,
        "ignored_folders": json.dumps(DEFAULT_IGNORED_FOLDERS),
        "protected_patterns": json.dumps(DEFAULT_PROTECTED_PATTERNS),
        "max_preview_size": str(DEFAULT_MAX_PREVIEW_SIZE),
        "allowed_text_extensions": json.dumps(DEFAULT_TEXT_EXTENSIONS),
    }
    for key, value in defaults.items():
        existing = db.scalar(select(Setting).where(Setting.key == key))
        if not existing:
            db.add(Setting(key=key, value=value))
    db.commit()


def _seed_sample_projects(db: Session) -> None:
    count = db.scalar(select(Project).limit(1))
    if count:
        return
    for seed in SAMPLE_PROJECT_SEEDS:
        db.add(Project(**seed))
    db.commit()


def init_db() -> None:
    _ensure_dirs()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        _seed_settings(db)
        _seed_sample_projects(db)


def get_setting(db: Session, key: str, default: str = "") -> str:
    row = db.scalar(select(Setting).where(Setting.key == key))
    return row.value if row else default


def set_setting(db: Session, key: str, value: str) -> None:
    row = db.scalar(select(Setting).where(Setting.key == key))
    if row:
        row.value = value
    else:
        db.add(Setting(key=key, value=value))
    db.commit()


def get_json_setting(db: Session, key: str, default: list) -> list:
    raw = get_setting(db, key, json.dumps(default))
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return default
