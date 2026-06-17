# Local Ubuntu Setup

Guide for running Project Control Center on Ubuntu (22.04+ or similar). No Node.js or npm required for normal use.

## Prerequisites

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip git
```

Optional: register real project folders that are already git repositories if you want git status pages to work.

## Install

```bash
cd /path/to/project-control-center
python3 -m venv .venv
source .venv/bin/activate
make install
# or: pip install -r requirements.txt
```

## Run

```bash
make run
# or: python3 run.py
```

Open [http://localhost:3030](http://localhost:3030).

Default bind address is `0.0.0.0:3030` (all interfaces). For localhost-only testing you can set:

```bash
flask --app app run --host 127.0.0.1 --port 3030
```

## Reset database

Removes all project registrations from SQLite (does **not** touch registered project folders):

```bash
make clean-db
make run
```

On next startup the app imports `registry.json` if present and the DB is empty, otherwise seeds demo projects from `app/config.py`.

## Register your projects

1. Sidebar → **Add Project Registration**
2. Enter display name and **absolute path** to an existing folder (e.g. `/home/you/projects/my-app`)
3. Save — only SQLite metadata is written

Use **Manage Project Registration Metadata** on a project page to update display fields or mark inactive.

## Run tests

```bash
make test
make audit   # security-focused subset
```

## Data locations

| Path | Purpose |
|------|---------|
| `data/project_control_center.db` | SQLite registrations |
| `data/exports/mindmaps/` | Downloaded mindmap `.mmd` files |

## systemd (future)

A systemd unit file is **not** included in the MVP. See [docs/future_scope.md](future_scope.md). For now, run in a terminal or use `tmux`/`screen` for persistence.

## Troubleshooting

| Issue | Check |
|-------|-------|
| Port in use | Change `PORT=3031 make run` |
| Project path missing | Verify absolute path exists on disk |
| Git pages empty | `git` installed; folder is a git repo |
| Permission errors | App user can read project directory |

See also [README.md](../README.md) and [docs/security_notes.md](security_notes.md).
