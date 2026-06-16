"""Pytest configuration and shared fixtures.

Environment variables are set at module level — BEFORE any app imports —
so that pydantic-settings picks them up when ``Settings()`` is first
instantiated.
"""
from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

# ── Must happen before any 'app' import ───────────────────────────────────────
_TEST_DIR = Path(tempfile.mkdtemp(prefix="pcc_test_"))
os.environ["DB_PATH"] = str(_TEST_DIR / "projects.db")
os.environ["DEBUG"] = "false"
# ─────────────────────────────────────────────────────────────────────────────

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.services.seed import seed_sample_projects


# ── In-memory SQLite engine for test API calls ────────────────────────────────

_MEM_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(_MEM_ENGINE, "connect")
def _set_pragmas(dbapi_conn, _):
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA foreign_keys=ON")
    cur.close()


Base.metadata.create_all(_MEM_ENGINE)
_MemSession = sessionmaker(bind=_MEM_ENGINE, autocommit=False, autoflush=False)

# Seed the in-memory DB once so tests see sample projects by default
_bootstrap = _MemSession()
seed_sample_projects(_bootstrap)
_bootstrap.close()


# ── Override the get_db dependency ───────────────────────────────────────────

def _override_get_db():
    db = _MemSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_get_db


# ── Session-scoped test client ────────────────────────────────────────────────

@pytest.fixture(scope="session")
def client() -> TestClient:
    """A single TestClient instance for the whole test session."""
    with TestClient(app, raise_server_exceptions=True) as c:
        yield c


# ── Function-scoped DB session for setup / teardown in individual tests ───────

@pytest.fixture()
def db():
    """A fresh database session; rolled back after each test."""
    session = _MemSession()
    yield session
    session.rollback()
    session.close()


# ── Session cleanup ───────────────────────────────────────────────────────────

@pytest.fixture(scope="session", autouse=True)
def _cleanup_test_dir():
    yield
    shutil.rmtree(_TEST_DIR, ignore_errors=True)
