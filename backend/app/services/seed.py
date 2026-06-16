"""Sample project seeder.

Populates the database with three demo projects on first startup.
The seeder is idempotent: it checks the row count before inserting.
"""
from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from ..models import Project

# ── Sample project metadata ───────────────────────────────────────────────────

SAMPLE_PROJECTS: list[dict] = [
    {
        "id": "todo-app",
        "name": "TodoApp (React)",
        "path": "/home/xx/projects/todo-app",
        "language": "JavaScript",
        "description": "A full-stack React + Node todo application with authentication.",
        "tags": ["react", "node", "mongodb"],
        "registered": date(2026, 5, 10),
    },
    {
        "id": "api-service",
        "name": "API Service (Node)",
        "path": "/home/xx/projects/api-service",
        "language": "TypeScript",
        "description": "REST API microservice with JWT auth, rate limiting, and OpenAPI docs.",
        "tags": ["typescript", "express", "postgres"],
        "registered": date(2026, 4, 22),
    },
    {
        "id": "data-pipeline",
        "name": "Data Pipeline (Python)",
        "path": "/home/xx/projects/data-pipeline",
        "language": "Python",
        "description": "ETL pipeline for ingesting, transforming and loading sensor data.",
        "tags": ["python", "pandas", "airflow"],
        "registered": date(2026, 3, 15),
    },
]

# ── Sample tree fixtures ──────────────────────────────────────────────────────
# Used when the registered path does not exist on disk.

SAMPLE_TREES: dict[str, dict] = {
    "todo-app": {
        "name": "todo-app",
        "type": "dir",
        "children": [
            {
                "name": "src",
                "type": "dir",
                "children": [
                    {"name": "App.tsx", "type": "file", "size": 2340},
                    {"name": "index.tsx", "type": "file", "size": 512},
                    {
                        "name": "components",
                        "type": "dir",
                        "children": [
                            {"name": "TodoList.tsx", "type": "file", "size": 1820},
                            {"name": "TodoItem.tsx", "type": "file", "size": 940},
                            {"name": "AddTodo.tsx", "type": "file", "size": 760},
                            {"name": "Auth.tsx", "type": "file", "size": 1400},
                        ],
                    },
                    {
                        "name": "hooks",
                        "type": "dir",
                        "children": [
                            {"name": "useAuth.ts", "type": "file", "size": 680},
                            {"name": "useTodos.ts", "type": "file", "size": 920},
                        ],
                    },
                    {
                        "name": "api",
                        "type": "dir",
                        "children": [
                            {"name": "client.ts", "type": "file", "size": 540},
                            {"name": "todos.ts", "type": "file", "size": 870},
                        ],
                    },
                ],
            },
            {
                "name": "server",
                "type": "dir",
                "children": [
                    {"name": "index.js", "type": "file", "size": 380},
                    {"name": "routes.js", "type": "file", "size": 1240},
                    {"name": "models.js", "type": "file", "size": 660},
                    {"name": "middleware.js", "type": "file", "size": 480},
                ],
            },
            {"name": "package.json", "type": "file", "size": 1120},
            {"name": "tsconfig.json", "type": "file", "size": 420},
            {"name": "README.md", "type": "file", "size": 2800},
            {"name": "docker-compose.yml", "type": "file", "size": 560},
        ],
    },
    "api-service": {
        "name": "api-service",
        "type": "dir",
        "children": [
            {
                "name": "src",
                "type": "dir",
                "children": [
                    {"name": "main.ts", "type": "file", "size": 620},
                    {"name": "app.ts", "type": "file", "size": 1100},
                    {
                        "name": "routes",
                        "type": "dir",
                        "children": [
                            {"name": "auth.ts", "type": "file", "size": 1340},
                            {"name": "users.ts", "type": "file", "size": 980},
                            {"name": "items.ts", "type": "file", "size": 870},
                        ],
                    },
                    {
                        "name": "middleware",
                        "type": "dir",
                        "children": [
                            {"name": "auth.ts", "type": "file", "size": 540},
                            {"name": "rateLimit.ts", "type": "file", "size": 320},
                            {"name": "validate.ts", "type": "file", "size": 420},
                        ],
                    },
                    {
                        "name": "db",
                        "type": "dir",
                        "children": [
                            {"name": "client.ts", "type": "file", "size": 280},
                            {
                                "name": "migrations",
                                "type": "dir",
                                "children": [
                                    {"name": "001_init.sql", "type": "file", "size": 1840},
                                    {"name": "002_add_items.sql", "type": "file", "size": 660},
                                ],
                            },
                        ],
                    },
                    {
                        "name": "types",
                        "type": "dir",
                        "children": [{"name": "index.ts", "type": "file", "size": 740}],
                    },
                ],
            },
            {
                "name": "tests",
                "type": "dir",
                "children": [
                    {"name": "auth.test.ts", "type": "file", "size": 1640},
                    {"name": "users.test.ts", "type": "file", "size": 1280},
                ],
            },
            {"name": "package.json", "type": "file", "size": 1340},
            {"name": "tsconfig.json", "type": "file", "size": 560},
            {"name": "openapi.yaml", "type": "file", "size": 4200},
            {"name": "Dockerfile", "type": "file", "size": 380},
            {"name": "README.md", "type": "file", "size": 3100},
        ],
    },
    "data-pipeline": {
        "name": "data-pipeline",
        "type": "dir",
        "children": [
            {
                "name": "pipeline",
                "type": "dir",
                "children": [
                    {"name": "__init__.py", "type": "file", "size": 120},
                    {"name": "extract.py", "type": "file", "size": 1640},
                    {"name": "transform.py", "type": "file", "size": 2180},
                    {"name": "load.py", "type": "file", "size": 1120},
                    {"name": "config.py", "type": "file", "size": 480},
                ],
            },
            {
                "name": "dags",
                "type": "dir",
                "children": [
                    {"name": "sensor_etl.py", "type": "file", "size": 1320},
                    {"name": "cleanup.py", "type": "file", "size": 560},
                ],
            },
            {
                "name": "tests",
                "type": "dir",
                "children": [
                    {"name": "test_extract.py", "type": "file", "size": 980},
                    {"name": "test_transform.py", "type": "file", "size": 1240},
                ],
            },
            {
                "name": "notebooks",
                "type": "dir",
                "children": [
                    {"name": "exploration.ipynb", "type": "file", "size": 8400},
                    {"name": "validation.ipynb", "type": "file", "size": 4200},
                ],
            },
            {"name": "requirements.txt", "type": "file", "size": 340},
            {"name": "setup.py", "type": "file", "size": 420},
            {"name": "airflow.cfg", "type": "file", "size": 2100},
            {"name": "README.md", "type": "file", "size": 2600},
        ],
    },
}


def seed_sample_projects(db: Session) -> None:
    """Insert the three demo projects if the table is empty."""
    if db.query(Project).count() > 0:
        return

    for data in SAMPLE_PROJECTS:
        project = Project(
            id=data["id"],
            name=data["name"],
            path=data["path"],
            language=data["language"],
            description=data["description"],
            tags=data["tags"],
            registered=data["registered"],
            is_sample=True,
        )
        db.add(project)

    db.commit()
