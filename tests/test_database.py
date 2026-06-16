"""Tests for SQLite database initialization and legacy import."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from sqlalchemy import select

from app.config import SAMPLE_PROJECTS
from app.database import bootstrap_database, configure_database, count_projects, get_session, init_database
from app.models import Project, Setting
from app.registry import load_registry


@pytest.fixture
def empty_db(tmp_path):
    db_path = tmp_path / "empty.db"
    configure_database(db_path)
    init_database()
    return db_path


def test_database_initialization(empty_db):
    with get_session() as session:
        assert count_projects(session) == 0


def test_bootstrap_seeds_settings(empty_db):
    bootstrap_database()
    with get_session() as session:
        assert session.scalar(select(Setting).where(Setting.key == "app_title")) is not None


def test_sample_project_seeding(empty_db, tmp_path, monkeypatch):
    monkeypatch.setattr("app.database.REGISTRY_FILE", tmp_path / "missing_registry.json")
    bootstrap_database()
    with get_session() as session:
        count = count_projects(session)
    assert count == len(SAMPLE_PROJECTS)
    projects = load_registry(active_only=False)
    assert len(projects) == len(SAMPLE_PROJECTS)


def test_registry_json_one_time_import(tmp_path, monkeypatch):
    db_path = tmp_path / "import.db"
    registry_file = tmp_path / "registry.json"
    registry_file.write_text(
        json.dumps(
            [
                {
                    "id": "imported-one",
                    "name": "Imported Project",
                    "path": "/tmp/imported",
                    "project_type": "Python",
                    "description": "from legacy json",
                    "tags": ["legacy"],
                    "registered": "2026-01-01",
                }
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr("app.database.REGISTRY_FILE", registry_file)
    configure_database(db_path)
    bootstrap_database()
    projects = load_registry(active_only=False)
    assert len(projects) == 1
    assert projects[0]["id"] == "imported-one"
    assert projects[0]["name"] == "Imported Project"
    with get_session() as session:
        flag = session.scalar(select(Setting).where(Setting.key == "registry_json_imported"))
        assert flag is not None
        assert flag.value == "true"


def test_registry_import_skipped_when_db_has_projects(tmp_path, monkeypatch):
    db_path = tmp_path / "skip.db"
    registry_file = tmp_path / "registry.json"
    registry_file.write_text(
        json.dumps([{"id": "ignored", "name": "Ignored", "path": "/tmp/x"}]),
        encoding="utf-8",
    )
    monkeypatch.setattr("app.database.REGISTRY_FILE", registry_file)
    configure_database(db_path)
    init_database()
    with get_session() as session:
        session.add(
            Project(
                slug="existing",
                name="Existing",
                path="/tmp/existing",
                project_type="General",
                tags="[]",
            )
        )
    bootstrap_database()
    projects = load_registry(active_only=False)
    assert len(projects) == 1
    assert projects[0]["id"] == "existing"
