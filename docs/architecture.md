# Architecture

## Overview

Project Control Center is a local, read-only **Flask** web application for inspecting multiple project folders from a single dashboard. Project registration metadata is stored in **SQLite**.

## Stack

| Layer | Technology |
|-------|------------|
| Runtime | Python 3.11+ |
| Web framework | Flask 3.x |
| Templates | Jinja2 |
| Database | SQLite (`data/project_control_center.db`) |
| ORM | SQLAlchemy 2.x |
| Frontend | Server-rendered HTML + CSS (`public/style.css`, `public/phase3.css`) |
| Tests | pytest |

## Directory layout

```
app/
  __init__.py           Flask factory
  config.py             Constants and sample project seeds
  database.py           SQLite engine, bootstrap, legacy import
  models.py             SQLAlchemy models (Project, Setting)
  registry.py           Project CRUD and dict adapters for services
  routes/               Flask blueprints
  services/             Business logic (scanner, git, tasks, search, summary)
  templates/            Jinja2 HTML
data/
  project_control_center.db
legacy_node_mvp/        Deprecated Node.js MVP (reference only)
public/                 Static CSS
tests/
docs/
run.py                  Normal entry point
```

## Data flow

1. **Registration** — Project metadata stored in SQLite `projects` table.
2. **Legacy import** — On first startup, if DB is empty and `registry.json` exists, projects are imported once.
3. **Sample seed** — If DB is empty and no `registry.json`, demo projects are seeded from `config.SAMPLE_PROJECTS`.
4. **Scan** — On page load, services walk the filesystem on demand (respecting ignore/protected rules).
5. **File tree** — `build_file_tree()` returns nested metadata tree at `/projects/{id}/tree`.
6. **File viewer** — `build_file_preview()` serves read-only previews at `/projects/{id}/file?path=`.
7. **Mindmap** — `generate_mindmap_for_project()` builds Mermaid text at `/projects/{id}/mindmap`; exports to `data/exports/mindmaps/`.
8. **Git** — Read-only git subprocess calls via `git_service`.
9. **Tasks** — Regex extraction from safe text files via `task_extraction`.

## Database schema

### `projects`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | Internal autoincrement |
| slug | TEXT UNIQUE | URL identifier (legacy registry `id`) |
| name | TEXT | Display name |
| path | TEXT | Absolute filesystem path |
| project_type | TEXT | e.g. Python, JavaScript |
| description | TEXT | Optional |
| tags | TEXT | JSON array string |
| created_at | DATETIME | UTC |
| updated_at | DATETIME | UTC |
| last_scanned_at | DATETIME | Nullable |
| is_active | BOOLEAN | Inactive projects excluded from scans |

### `settings`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| key | TEXT UNIQUE | e.g. `app_title`, `registry_json_imported` |
| value | TEXT | |

## Legacy: registry.json

`registry.json` at the repo root is **not** the runtime source of truth. It is used only for a **one-time import** when SQLite has no projects. The file is never deleted automatically.

## Deprecated: Node.js MVP

The original Express SPA lives in `legacy_node_mvp/`. Do not run `npm start` for normal use.

## Safety model

- No write operations on registered project folders
- Registration UI changes SQLite metadata only
- Protected file patterns block content display
- Path traversal prevented via `resolve_safe_project_file()` and `is_path_inside_root()`
- File viewer limited to allowlisted extensions and 1 MB max size
- Secrets masked in Git URLs, search snippets, file previews, and mindmap labels

## Extension points (future)

- `scan_cache` table for persisted scan results
- Settings UI backed by `settings` table
- AI integrations (out of scope for MVP)
