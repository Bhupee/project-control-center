# Route Inventory

All routes in the Flask application. Normal runtime entry point: `python3 run.py` or `make run`.

| Method | Path | Purpose | Write scope |
|--------|------|---------|-------------|
| GET | `/` | Dashboard — project list, task counts, git overview | Read-only |
| GET | `/projects/add` | Add project registration form | Read-only (form display) |
| POST | `/projects/add` | Save new project registration | **SQLite metadata only** |
| GET | `/projects/{id}/manage` | Manage registration metadata form | Read-only (form display) |
| POST | `/projects/{id}/manage` | Update registration metadata | **SQLite metadata only** |
| GET | `/projects/{id}` | Project detail — markers, git summary | Read-only |
| GET | `/projects/{id}/git` | Full git status view | Read-only |
| GET | `/projects/{id}/summary` | Project summary — tech, risks, stats | Read-only |
| GET | `/projects/{id}/tree` | File tree — metadata only | Read-only |
| GET | `/projects/{id}/file?path=` | Secure read-only file preview | Read-only |
| GET | `/projects/{id}/mindmap` | Mermaid mindmap page | Read-only |
| GET | `/projects/{id}/mindmap/export` | Download `.mmd` mindmap export | **Export to `data/exports/mindmaps/` only** |
| GET | `/projects/{id}/tasks` | Per-project task markers | Read-only |
| GET | `/tasks` | Global task list with filters | Read-only |
| GET | `/search` | Global search | Read-only |
| GET | `/projects/{id}/search` | Per-project search | Read-only |

## Blueprints

| Blueprint | Module | Routes |
|-----------|--------|--------|
| `dashboard` | `app/routes/dashboard.py` | `/`, `/projects/{id}`, git, summary, tree, file, mindmap |
| `projects` | `app/routes/projects.py` | `/projects/add`, `/projects/{id}/manage` |
| `tasks` | `app/routes/tasks.py` | `/tasks`, `/projects/{id}/tasks` |
| `search` | `app/routes/search.py` | `/search`, `/projects/{id}/search` |

## What never happens via HTTP

- No routes edit, delete, rename, or move files in registered project folders
- No Git write commands (commit, push, pull, reset, etc.)
- No file upload endpoints
- No project deletion endpoint
- No authentication or admin API

## Static assets

| Path | Purpose |
|------|---------|
| `/static/style.css` | Base styles |
| `/static/phase3.css` | Layout and feature styles |

Served from `public/` by Flask `static_folder`.
