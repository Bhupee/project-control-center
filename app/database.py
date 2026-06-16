"""Database setup — SQLite via SQLAlchemy."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Generator

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from app.config import (
    DATA_DIR,
    DB_PATH,
    DEFAULT_IGNORED_FOLDERS,
    EXPORTS_DIR,
    PROTECTED_PATTERNS,
    SAMPLE_PROJECTS_DIR,
)
from app.models import Base, Project, Setting

# Ensure data directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
(DATA_DIR / "exports").mkdir(parents=True, exist_ok=True)

engine = create_engine(
    f"sqlite:///{DB_PATH}",
    connect_args={"check_same_thread": False},
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ── Default settings ──────────────────────────────────────────────────────────

DEFAULT_SETTINGS: dict[str, str] = {
    "app_title": "Project Control Center",
    "ignored_folders": json.dumps(DEFAULT_IGNORED_FOLDERS),
    "protected_patterns": json.dumps(PROTECTED_PATTERNS),
    "max_preview_bytes": "1048576",
    "allowed_text_extensions": json.dumps([
        ".md", ".txt", ".py", ".cpp", ".c", ".h", ".hpp", ".ino",
        ".js", ".ts", ".html", ".css", ".json", ".yaml", ".yml",
        ".toml", ".ini", ".sh", ".kt", ".java", ".xml", ".csv",
        ".rs", ".go", ".rb", ".php", ".swift", ".sql",
    ]),
}

# ── Sample project seeds ──────────────────────────────────────────────────────

SAMPLE_SEEDS = [
    {
        "name": "ESP32 Modbus Controller",
        "path": str(SAMPLE_PROJECTS_DIR / "esp32_modbus_controller"),
        "project_type": "Embedded / ESP32",
        "description": "ESP32-based Modbus RS485 controller for industrial sensor reading.",
        "tags": "esp32,modbus,rs485,embedded,c++",
    },
    {
        "name": "FastAPI Backend",
        "path": str(SAMPLE_PROJECTS_DIR / "fastapi_backend"),
        "project_type": "Backend / FastAPI",
        "description": "REST API microservice built with FastAPI, SQLAlchemy, and Pydantic.",
        "tags": "python,fastapi,sqlalchemy,rest,api",
    },
    {
        "name": "Android App Sample",
        "path": str(SAMPLE_PROJECTS_DIR / "android_app_sample"),
        "project_type": "Android App",
        "description": "Kotlin Android application with MVVM architecture and Room database.",
        "tags": "android,kotlin,mvvm,room",
    },
    {
        "name": "WordPress Site Sample",
        "path": str(SAMPLE_PROJECTS_DIR / "wordpress_site_sample"),
        "project_type": "WordPress / Website",
        "description": "Custom WordPress theme and plugin development.",
        "tags": "wordpress,php,css,theme,plugin",
    },
    {
        "name": "Study Notes",
        "path": str(SAMPLE_PROJECTS_DIR / "study_notes_sample"),
        "project_type": "UPSC / UP PCS Study Notes",
        "description": "Structured study notes and revision materials.",
        "tags": "notes,study,documentation,markdown",
    },
]


def init_db() -> None:
    """Create tables and seed defaults on first run."""
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        # Seed default settings
        for key, value in DEFAULT_SETTINGS.items():
            exists = db.execute(
                text("SELECT id FROM settings WHERE key = :k"), {"k": key}
            ).fetchone()
            if not exists:
                db.add(Setting(key=key, value=value))

        # Seed sample projects on first run
        count = db.execute(text("SELECT COUNT(*) FROM projects")).scalar()
        if count == 0:
            for seed in SAMPLE_SEEDS:
                db.add(Project(**seed))

        db.commit()


def get_setting(db: Session, key: str, default: str = "") -> str:
    row = db.execute(
        text("SELECT value FROM settings WHERE key = :k"), {"k": key}
    ).fetchone()
    return row[0] if row else default
