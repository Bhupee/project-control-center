# Architecture

## Overview

Project Control Center is a local, read-only FastAPI web application for inspecting multiple project folders from a single dashboard.

## Stack

| Layer | Technology |
|-------|------------|
| Runtime | Python 3.11+ |
| Web framework | FastAPI |
| Templates | Jinja2 |
| Database | SQLite (`data/project_control_center.db`) |
| Frontend | Plain HTML/CSS, minimal vanilla JS |
| Charts | Mermaid.js (CDN, mindmap page only) |

## Directory Layout

```
app/
  main.py           # Routes and request handlers
  database.py       # SQLite engine and seeding
  models.py         # SQLAlchemy models
  security.py       # Path traversal, protected files, secret masking
  config.py         # Defaults and constants
  services/         # Business logic (scanner, git, tasks, etc.)
  integrations/     # Future integration placeholders
  templates/        # Jinja2 HTML templates
  static/           # CSS and minimal JS
sample_projects/    # Demo projects seeded on first run
data/               # SQLite DB and mindmap exports
tests/              # pytest suite
docs/               # Documentation
```

## Data Flow

1. **Registration** — Project metadata stored in SQLite `projects` table (not `registry.json`).
2. **Scan** — On dashboard load or rescan, `scanner_service` walks the filesystem (respecting ignore patterns).
3. **Cache** — Scan results stored in `scan_cache` table as JSON.
4. **Git** — Read-only `git` subprocess calls via `git_service`.
5. **Tasks** — Regex extraction from safe text files via `task_service`.
6. **Preview** — File content read through `file_service` with size/type/protection checks.

## Safety Model

- No write operations on registered project folders
- Protected file patterns block content display
- Path traversal prevented via `resolve_safe_path()`
- Secrets masked in Git URLs and displayed strings
- Default bind: `127.0.0.1:8000` (localhost only)

## Extension Points

- `app/integrations/` — placeholder modules for Repomix, OpenGrok, Gitea, etc.
- `settings` table — app-level configuration without touching project files
