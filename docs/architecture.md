# Architecture

## Overview

Project Control Center is a local-only, read-only web dashboard built with Python/FastAPI.
It scans registered local project folders and displays metadata, file trees, tasks, Git status,
summaries, and Mermaid mindmaps — all from one place.

## Stack

| Layer       | Technology                        |
|-------------|-----------------------------------|
| Web server  | FastAPI + Uvicorn                 |
| Templates   | Jinja2                            |
| Database    | SQLite (via SQLAlchemy ORM)       |
| Frontend    | Plain HTML/CSS + minimal vanilla JS |
| Charts      | Mermaid.js (CDN, mindmaps only)   |
| Testing     | pytest                            |

## Directory Structure

```
project-control-center/
├── app/
│   ├── main.py              # FastAPI app, all routes
│   ├── database.py          # SQLite setup, session, seeding
│   ├── models.py            # SQLAlchemy ORM models
│   ├── schemas.py           # Pydantic schemas
│   ├── config.py            # All configuration constants
│   ├── security.py          # Path safety, secret masking, protected-file detection
│   ├── services/
│   │   ├── scanner_service.py   # Filesystem scanner
│   │   ├── file_service.py      # Safe file viewer
│   │   ├── git_service.py       # Read-only git status
│   │   ├── task_service.py      # TODO/FIXME/BUG extraction
│   │   ├── summary_service.py   # Technology detection, risk indicators
│   │   ├── mindmap_service.py   # Mermaid mindmap generation
│   │   └── search_service.py    # Cross-project search
│   ├── integrations/        # Future integration stubs
│   ├── templates/           # Jinja2 HTML templates
│   └── static/              # CSS + JS
├── sample_projects/         # Demo projects seeded on first run
├── data/                    # SQLite DB + mindmap exports
├── docs/                    # Documentation
└── tests/                   # pytest tests
```

## Data Flow

1. User opens browser → FastAPI route handler
2. Route calls one or more services (scanner, git, tasks, etc.)
3. Services read from filesystem (never write to project folders)
4. Services query/update SQLite for metadata only
5. Route renders Jinja2 template with data
6. HTML response sent to browser

## Database Schema

### projects
Stores project registration metadata. Never stores file contents.

### settings
Key-value store for app-level configuration (ignored folders, protected patterns, etc.).

### scan_cache (optional)
Stores scan results to avoid re-scanning on every page load.

## Security Model

- App is strictly read-only with respect to registered project folders.
- Path traversal is blocked in `security.py:safe_join()`.
- Protected file patterns prevent sensitive file contents from being displayed.
- Secret masking redacts credentials in Git remote URLs.
- No authentication is required because the app is local-only by default.
