# Project Control Center

A **local, read-only web dashboard** for managing and inspecting multiple local project folders from one place. Register projects, browse file trees, extract TODO/FIXME/BUG markers, view Git status, read auto-generated summaries, and inspect Mermaid mindmaps — all from one tab.

> **MVP: strictly read-only.** No file editing, no file deletion, no Git push/pull/commit, no public hosting by default.

---

## Features

- **Project registry** — SQLite-backed project metadata (replaces `registry.json`)
- **File tree** — collapsible tree with search and important-files filter
- **TODO scanner** — extracts `TODO`, `FIXME`, `BUG`, `HACK`, `NOTE`, `REVIEW`, `WARNING`
- **Git status** — read-only branch, clean/dirty, commits, masked remote URLs
- **Project summary** — technology detection, LOC estimate, risk indicators
- **Mermaid mindmap** — auto-generated with export to `data/exports/mindmaps/`
- **Global search** — projects, filenames, safe file contents, tasks
- **Protected files** — `.env`, keys, credentials hidden by default
- **Sample projects** — five demo projects seeded on first run

---

## Quick Start (Ubuntu)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open: **http://127.0.0.1:8000**

Or use Makefile:

```bash
make install
make run
```

---

## Mobile / LAN Access

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

> **Warning:** Only use `0.0.0.0` on a **trusted network**. There is no authentication in the MVP. See [docs/mobile_lan_access.md](docs/mobile_lan_access.md).

---

## Add Projects

1. **Sample projects** — included automatically on first run from `sample_projects/`
2. **Real projects** — go to **Add Project**, enter name and absolute path

Use **Manage Project Registration Metadata** to update display name, type, tags, or active flag. This only changes SQLite metadata — never your project files.

---

## Protected File Safety

Files matching protected patterns (`.env`, `*.pem`, `*token*`, etc.) show name and metadata only. Content is never displayed. See [docs/security_notes.md](docs/security_notes.md).

---

## Testing

```bash
pytest
# or
make test
```

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| Backend | Python 3.11+, FastAPI |
| Templates | Jinja2 |
| Database | SQLite |
| Frontend | Plain HTML/CSS, minimal JS |
| Tests | pytest |

**No npm required** for normal use. The previous Node.js implementation has been replaced.

---

## Project Structure

```
app/                  # FastAPI application
sample_projects/      # Demo projects
data/                 # SQLite DB and exports
docs/                 # Documentation
tests/                # pytest suite
requirements.txt
Makefile
```

---

## Known Limitations

- No authentication (localhost recommended)
- Git features require `git` installed and a valid repo
- Mermaid rendering uses CDN (offline mindmap source still copyable)
- Large/binary files cannot be previewed
- Scan cache may be stale until Rescan is clicked
- Path must exist for full filesystem scan (registration allowed without path)

---

## Documentation

- [Architecture](docs/architecture.md)
- [Ubuntu Setup](docs/local_ubuntu_setup.md)
- [LAN Access](docs/mobile_lan_access.md)
- [Security](docs/security_notes.md)
- [Testing Checklist](docs/testing_checklist.md)
- [Future Scope](docs/future_scope.md)

---

## Legacy npm App (Deprecated)

The previous `npm install && npm start` (port 3030) implementation has been removed. Use the Python setup above.
