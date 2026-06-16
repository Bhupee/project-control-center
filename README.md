# Project Control Center

A **local, read-only web dashboard** for inspecting multiple software project folders from one place. Register projects, browse task markers, view Git status, search files, and read auto-generated summaries — all from server-rendered Flask pages.

> **MVP constraints:** strictly read-only. No file editing, no file deletion, no Git push/pull/commit, no public hosting by default.

---

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python3 run.py
# open http://localhost:3030
```

Alternative:

```bash
flask --app app run --host 0.0.0.0 --port 3030
```

**No npm or Node.js is required** for normal use.

---

## Architecture

| Layer | Technology |
|-------|------------|
| Backend | Flask 3.x + Jinja2 templates |
| Database | SQLite (`data/project_control_center.db`) |
| Project storage | SQLite `projects` table |
| Legacy import | `registry.json` (one-time import only) |
| Tests | pytest |

See [docs/architecture.md](docs/architecture.md) for details.

---

## Features (Phases 3–6.5)

- **Project registration** — add/manage metadata in SQLite (name, type, description, tags, active flag)
- **Dashboard** — task marker counts and git overview
- **Tasks** — global and per-project TODO/FIXME/BUG/HACK/NOTE/REVIEW/WARNING scanner
- **Git status** — read-only branch, clean/dirty, commits, masked remote URLs
- **Search** — projects, filenames, safe file contents, task text
- **Project summary** — technology detection, risk indicators, file stats
- **File tree** — collapsible metadata tree with search and important-files filter
- **File viewer** — read-only preview for safe text files with line numbers and secret masking
- **Mindmap** — metadata-only Mermaid diagram with copy and export

---

## Routes

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/` | Dashboard |
| GET | `/projects/add` | Add project registration form |
| POST | `/projects/add` | Save new project registration |
| GET | `/projects/{id}/manage` | Manage registration metadata |
| POST | `/projects/{id}/manage` | Save registration metadata |
| GET | `/projects/{id}` | Project detail |
| GET | `/projects/{id}/git` | Git status |
| GET | `/projects/{id}/summary` | Project summary |
| GET | `/projects/{id}/tree` | File tree (metadata only) |
| GET | `/projects/{id}/file?path=` | Read-only file viewer |
| GET | `/projects/{id}/mindmap` | Mermaid project mindmap |
| GET | `/projects/{id}/mindmap/export` | Download mindmap `.mmd` file |
| GET | `/projects/{id}/tasks` | Project tasks |
| GET | `/tasks` | All tasks |
| GET | `/search` | Global search |
| GET | `/projects/{id}/search` | Project search |

---

## Project registration

Use **Add Project Registration** in the sidebar to register a local folder path.  
Use **Manage Project Registration Metadata** on a project page to update display name, type, description, tags, or active/inactive flag.

This only changes SQLite metadata — **never** your project files or folders.

There is no delete/remove/rename project action in the UI.

---

## SQLite database

**Location:** `data/project_control_center.db`

**Reset database** (removes all registrations):

```bash
rm -f data/project_control_center.db
python3 run.py
```

On next startup the app will:
1. Import `registry.json` if it exists and the database is empty
2. Otherwise seed bundled demo projects

---

## Legacy files

| Item | Status |
|------|--------|
| `registry.json` | Optional one-time import source (not deleted automatically) |
| `legacy_node_mvp/` | Deprecated Node.js MVP — not used by Flask app |

---

## Tests

```bash
python3 -m pytest -v
```

---

## Tech notes

- Protected files (`.env`, keys, lockfiles) are never displayed
- Git remote URLs and secrets are masked in output
- Default bind: `0.0.0.0:3030` — use only on trusted networks

See [docs/security_notes.md](docs/security_notes.md).
