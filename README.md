# Project Control Center

A **local, read-only web dashboard** for inspecting multiple software project folders from one place. Register projects, browse task markers, view Git status, search files, read summaries, explore file trees, preview safe text files, and generate Mermaid mindmaps — all from server-rendered Flask pages.

> **MVP constraints:** strictly read-only toward project folders. No file editing, no file deletion, no Git push/pull/commit. Registration changes SQLite metadata only.

---

## Stack

| Layer | Technology |
|-------|------------|
| Backend | **Flask 3.x** + **Jinja2** |
| Database | **SQLite** (`data/project_control_center.db`) |
| Frontend | Server-rendered HTML + CSS |
| Tests | pytest |

**No npm or Node.js is required** for normal use. The old Express MVP lives in `legacy_node_mvp/` for reference only.

---

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
make install                       # or: pip install -r requirements.txt
make run                           # http://localhost:3030
```

Or without Make:

```bash
pip install -r requirements.txt
python3 run.py
```

---

## Makefile commands

| Command | Description |
|---------|-------------|
| `make install` | Install Python dependencies |
| `make run` | Start app on `0.0.0.0:3030` |
| `make test` | Run full pytest suite |
| `make clean-db` | Remove SQLite DB (re-seeds on next run) |
| `make audit` | Run security-focused tests |

---

## Reset database

Removes all project registrations (does **not** modify registered project folders):

```bash
make clean-db
make run
```

On next startup: import `registry.json` if DB is empty and file exists, else seed demo projects.

---

## Project registration

- **Add Project Registration** (sidebar) — register a local folder path in SQLite
- **Manage Project Registration Metadata** — update name, type, description, tags, active flag

Paths in the database are never rewritten by the UI. There is **no delete/remove/rename project** action.

---

## Features (MVP)

- Project registration (SQLite metadata)
- Dashboard — task counts, git overview
- Tasks — TODO / FIXME / BUG / HACK / NOTE / REVIEW / WARNING scanner
- Git status — read-only branch, clean/dirty, masked remotes
- Search — projects, filenames, safe file contents, tasks
- Project summary — technology detection, risk indicators
- File tree — metadata-only, collapsible
- File viewer — read-only preview with line numbers and secret masking
- Mindmap — Mermaid diagram from metadata, export to `data/exports/mindmaps/`

Full route list: [docs/routes.md](docs/routes.md)

---

## Read-only limitations

- Does not edit, delete, rename, or upload files in registered projects
- Protected files (`.env`, keys, credentials) — metadata only, never previewed
- Git write commands blocked in `git_service`
- Exports written only under `data/exports/`
- No authentication in MVP

See [docs/security_notes.md](docs/security_notes.md).

---

## Mobile / LAN access

The app binds to **`0.0.0.0:3030`** by default. You can open it from a phone on the same Wi‑Fi using your PC's IP address.

**Warning:** no login — use only on trusted networks. See [docs/mobile_lan_access.md](docs/mobile_lan_access.md).

---

## Documentation

| Doc | Description |
|-----|-------------|
| [docs/architecture.md](docs/architecture.md) | System design |
| [docs/security_notes.md](docs/security_notes.md) | Security model |
| [docs/routes.md](docs/routes.md) | HTTP route inventory |
| [docs/local_ubuntu_setup.md](docs/local_ubuntu_setup.md) | Ubuntu install guide |
| [docs/testing_checklist.md](docs/testing_checklist.md) | Manual QA checklist |
| [docs/future_scope.md](docs/future_scope.md) | Planned post-MVP features |

---

## Tests

```bash
make test
make audit
```

---

## Future features (not in MVP)

Scan cache, settings UI, authentication, AI summaries, Repomix/OpenGrok integrations, PlatformIO/MQTT/Modbus viewers, systemd unit, PWA improvements — see [docs/future_scope.md](docs/future_scope.md).

---

## Legacy

| Item | Status |
|------|--------|
| `registry.json` | Optional one-time SQLite import |
| `legacy_node_mvp/` | Deprecated Node.js MVP — **not** normal runtime |
