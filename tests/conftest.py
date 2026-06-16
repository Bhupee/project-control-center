"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from app import create_app
from app.database import init_database
from app.registry import create_project

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
SAMPLE_PROJECT = FIXTURES_DIR / "sample_project"


@pytest.fixture
def sample_project_path() -> Path:
    return SAMPLE_PROJECT


@pytest.fixture
def db_path(tmp_path) -> Path:
    return tmp_path / "test.db"


@pytest.fixture
def app(db_path):
    """Flask app with isolated SQLite database (no auto bootstrap)."""
    application = create_app(
        {
            "TESTING": True,
            "DB_PATH": str(db_path),
            "SKIP_BOOTSTRAP": True,
        }
    )
    init_database()
    return application


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def sample_project(app, sample_project_path) -> dict:
    return create_project(
        name="Sample Project",
        path=str(sample_project_path),
        project_type="Python",
        description="Test fixture project",
        tags=["python", "test"],
    )
