# Architecture

## Overview

Project Control Center is a local, read-only **Flask** web application for inspecting multiple project folders from a single dashboard. Project registration metadata is stored in **SQLite**. Phases 3–10 deliver the complete MVP without FastAPI or Node.js runtime.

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
  config.py             Constants, export paths, sample seeds
  database.py           SQLite engine, bootstrap, legacy import
  models.py             SQLAlchemy models (Project, Setting)
  registry.py           Project CRUD and dict adapters
  routes/               Flask blueprints (dashboard, projects, tasks, search)
  services/             Business logic
  templates/            Jinja2 HTML
data/
  project_control_center.db
  exports/mindmaps/     Mindmap .mmd exports (app-local only)
legacy_node_mvp/        Deprecated Node.js MVP (reference only)
public/                 Static CSS
tests/
docs/
Makefile                install, run, test, clean-db, audit
run.py                  Normal entry point
```

## Services

| Service | Role |
|---------|------|
| `scanner_service` | Metadata-only filesystem walks, file tree |
| `file_utils` | Protected/ignored rules, preview eligibility |
| `security` | Path validation, secret masking |
| `file_service` | Read-only file preview |
| `task_extraction` | TODO/FIXME marker scanner |
| `git_service` | Read-only git subprocess queries |
| `search_service` | Global/project search |
| `summary_service` | Project summary and tech detection |
| `mindmap_service` | Mermaid mindmap generation and export |

## Data flow

1. **Registration** — Metadata in SQLite `projects` table (POST `/projects/add`, `/projects/{id}/manage`).
2. **Legacy import** — One-time import from `registry.json` when DB is empty.
3. **Sample seed** — Demo projects from `config.SAMPLE_PROJECTS` if no import.
4. **On-demand scan** — Tree, summary, tasks, search walk registered paths read-only.
5. **File viewer** — Safe path resolve → bounded UTF-8 preview with masking.
6. **Mindmap export** — Writes only to `data/exports/mindmaps/`.

See [docs/routes.md](routes.md) for the full HTTP inventory.

## Database schema

### `projects`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | Internal autoincrement |
| slug | TEXT UNIQUE | URL identifier |
| name | TEXT | Display name |
| path | TEXT | Absolute filesystem path |
| project_type | TEXT | e.g. Python, JavaScript |
| description | TEXT | Optional |
| tags | TEXT | JSON array string |
| created_at | DATETIME | UTC |
| updated_at | DATETIME | UTC |
| last_scanned_at | DATETIME | Nullable |
| is_active | BOOLEAN | Inactive excluded from scans |

### `settings`

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PK | |
| key | TEXT UNIQUE | e.g. `registry_json_imported` |
| value | TEXT | |

## Safety model

- **Project folders:** read-only — no create/edit/delete/rename/move via HTTP
- **SQLite:** registration metadata writes only
- **Exports:** `data/exports/` only — never registered project paths
- **Protected files:** content never displayed; metadata may appear in tree/summary
- **Path traversal:** `resolve_safe_project_file()`, `is_path_inside_root()`
- **Symlinks:** unsafe external targets blocked in file viewer
- **Git:** allowlist of read-only commands; write commands rejected
- **Secrets:** `mask_secrets()` in search, previews, mindmap labels; masked git remotes

Full audit: [docs/security_notes.md](security_notes.md), `make audit`.

## Deprecated: Node.js MVP

`legacy_node_mvp/` is not used by `python3 run.py` or `make run`. Do not run `npm start` for normal operation.

## Post-MVP

See [docs/future_scope.md](future_scope.md) — scan cache, settings UI, auth, integrations, domain viewers.
