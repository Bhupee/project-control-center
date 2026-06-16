"""Project registry backed by a local JSON file."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import REGISTRY_FILE, SAMPLE_REGISTRY_FILE

SAMPLE_PROJECTS: list[dict[str, Any]] = [
    {
        "id": "todo-app",
        "name": "TodoApp (React)",
        "path": "/home/xx/projects/todo-app",
        "language": "JavaScript",
        "project_type": "JavaScript",
        "description": "A full-stack React + Node todo application with authentication.",
        "tags": ["react", "node", "mongodb"],
        "registered": "2026-05-10",
    },
    {
        "id": "api-service",
        "name": "API Service (Node)",
        "path": "/home/xx/projects/api-service",
        "language": "TypeScript",
        "project_type": "TypeScript",
        "description": "REST API microservice with JWT auth, rate limiting, and OpenAPI docs.",
        "tags": ["typescript", "express", "postgres"],
        "registered": "2026-04-22",
    },
    {
        "id": "data-pipeline",
        "name": "Data Pipeline (Python)",
        "path": "/home/xx/projects/data-pipeline",
        "language": "Python",
        "project_type": "Python",
        "description": "ETL pipeline for ingesting, transforming and loading sensor data.",
        "tags": ["python", "pandas", "airflow"],
        "registered": "2026-03-15",
    },
]


def _load_json(path: Path) -> list[dict[str, Any]] | None:
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if isinstance(data, list):
        return data
    return None


def load_registry() -> list[dict[str, Any]]:
    """Load projects from registry.json, falling back to bundled samples."""
    stored = _load_json(REGISTRY_FILE)
    if stored is not None:
        return stored

    sample = _load_json(SAMPLE_REGISTRY_FILE)
    if sample is not None:
        return sample

    return [dict(project) for project in SAMPLE_PROJECTS]


def save_registry(projects: list[dict[str, Any]]) -> None:
    REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY_FILE.write_text(json.dumps(projects, indent=2), encoding="utf-8")


def get_project(projects: list[dict[str, Any]], project_id: str) -> dict[str, Any] | None:
    for project in projects:
        if project.get("id") == project_id:
            return project
    return None


def list_project_types(projects: list[dict[str, Any]]) -> list[str]:
    types = sorted(
        {
            project.get("project_type") or project.get("language", "Unknown")
            for project in projects
        }
    )
    return types
