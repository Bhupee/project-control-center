# Project Control Center

A **local, read-only web dashboard** for managing and inspecting multiple software projects from one place.

> **MVP: Strictly read-only.** No files are edited, deleted, renamed, or created inside registered project folders.

---

## What it does

- **Project registry** — register local project folders by name + path; stored in SQLite
- **File tree** — collapsible tree with search and important/protected file highlighting
- **TODO scanner** — extracts `TODO`, `FIXME`, `BUG`, `HACK`, `NOTE`, `REVIEW`, `WARNING` markers
- **Git status** — branch, clean/dirty, recent commits, remote URL (credentials masked)
- **Project summary** — technology detection, LOC estimate, risk indicators, README summary
- **Mermaid mindmap** — auto-generated project structure mindmap with export
- **Global search** — search filenames and file contents across all projects
- **Read-only safety** — protected files hidden, path traversal blocked, no write operations

---

## Install on Ubuntu

```bash
# Clone or download the project
cd project-control-center

# Create virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

Or use the Makefile:

```bash
make install
```

---

## Run locally

```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open your browser at:

```
http://127.0.0.1:8000
```

Or with the Makefile:

```bash
make run
```

---

## Mobile / LAN access

> ⚠️ **WARNING:** Only use on a trusted private home network.

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
# or: make run-lan
```

Then open `http://<your-machine-ip>:8000` from your phone.

See `docs/mobile_lan_access.md` for full details and risks.

---

## Add sample projects

Sample projects are seeded automatically on the first run. They appear in the dashboard immediately.

---

## Add a real project

1. Open http://127.0.0.1:8000
2. Click **+ Add Project**
3. Enter the project name and full local path (e.g. `/home/user/projects/my-app`)
4. Select a project type and add an optional description/tags
5. Click **Register Project**

---

## Protected file safety

The following files are **never shown** (name and metadata only):

`.env`, `.env.*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `id_rsa`, `id_ed25519`,
`credentials.json`, `service-account.json`, `secrets.*`, `*secret*`, `*password*`,
`*token*`, `*.sqlite`, `*.db`

These patterns are configurable from the **Settings** page.

---

## Testing

```bash
# Activate venv first
source .venv/bin/activate

pytest
# or: make test
```

---

## Makefile commands

```bash
make install    # Create venv and install dependencies
make run        # Start server (local only)
make run-lan    # Start server (LAN — trusted networks only!)
make test       # Run pytest
make clean-db   # Delete database (resets all data)
```

---

## Project structure

```
project-control-center/
├── app/
│   ├── main.py             # FastAPI routes
│   ├── database.py         # SQLite setup + seeding
│   ├── models.py           # ORM models
│   ├── schemas.py          # Pydantic schemas
│   ├── config.py           # Configuration constants
│   ├── security.py         # Path safety, secret masking
│   ├── services/           # Scanner, file viewer, git, tasks, summary, mindmap, search
│   ├── integrations/       # Future integration stubs (not active)
│   ├── templates/          # Jinja2 HTML templates
│   └── static/             # CSS + JS
├── sample_projects/        # Demo projects (seeded automatically)
├── data/                   # SQLite DB + mindmap exports
├── docs/                   # Documentation
├── tests/                  # pytest tests
├── requirements.txt
├── pyproject.toml
├── Makefile
└── README.md
```

---

## Tech stack

| Component  | Technology                          |
|------------|-------------------------------------|
| Backend    | Python 3.11+ · FastAPI · Uvicorn   |
| Database   | SQLite via SQLAlchemy               |
| Templates  | Jinja2                              |
| Frontend   | Plain HTML/CSS + minimal vanilla JS |
| Mindmaps   | Mermaid.js (CDN)                    |
| Testing    | pytest                              |

No React. No Next.js. No npm required for normal use.

---

## Known limitations

- No authentication (local-only by default — safe for trusted LAN only)
- No file editing (read-only MVP by design)
- No Git write operations (read-only git status only)
- Mermaid mindmap preview requires an internet connection to load from CDN
- Large repositories may be slow on first scan

---

## Future scope

See `docs/future_scope.md` for planned features including:
AI summaries, Repomix export, Gitea/GitHub integration, Plane/OpenProject sync,
PlatformIO status, MQTT topic viewer, Modbus register map, authentication, and more.

---

## Documentation

- `docs/local_ubuntu_setup.md` — detailed Ubuntu setup guide
- `docs/mobile_lan_access.md` — LAN access instructions and risks
- `docs/security_notes.md` — security model and protected file rules
- `docs/architecture.md` — system architecture overview
- `docs/testing_checklist.md` — manual and automated testing checklist
- `docs/future_scope.md` — planned future features

---

> **Previous implementation:** The original Node.js/Express implementation (`server.js`, `sample-data.js`)
> has been replaced by this Python/FastAPI implementation.
> The `package.json` and `package-lock.json` files are kept for reference only.
> npm is not required for normal use.
