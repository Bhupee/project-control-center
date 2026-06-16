# Security Notes

## Read-Only MVP

This application is strictly read-only toward registered project folders. It does not:

- Edit, delete, rename, or create files in registered projects
- Run Git write commands (commit, push, pull, reset, etc.)
- Execute shell commands in project folders (except read-only `git` queries)
- Upload files to project folders

## Registration metadata

**Add Project Registration** and **Manage Project Registration Metadata** write only to the local SQLite database (`data/project_control_center.db`). They never modify files inside registered project paths.

There is no UI to delete, remove, rename, or move projects or files.

## Protected files

Files matching protected patterns show metadata only during scans. Content is never displayed.

Default protected basenames include:

- `.env`, `.env.local`, `.env.production`
- `registry.json`, lockfiles (`package-lock.json`, `poetry.lock`, …)
- `id_rsa`, `id_ed25519`, `credentials.json`, `secrets.json`
- Extensions: `.pem`, `.key`, `.p12`, `.pfx`

## Path traversal

Filesystem walks verify paths stay inside the registered project root via `is_path_inside_root()`.

## Secret masking

Git remote URLs and strings containing tokens/passwords are masked before display. Search snippets use `mask_secrets()`.

## SQLite database

The database contains project registration metadata only — not file contents or secrets from project folders. Resetting the database removes registrations but does not touch project folders.

## Network exposure

- Default bind: `0.0.0.0:3030` via `run.py`
- Use only on trusted networks; no authentication in MVP

## Ignored folders

Scanner skips common build/cache directories (`.git`, `node_modules`, `.venv`, etc.).

## Legacy registry.json

If present, `registry.json` is imported once into SQLite. Treat it as legacy configuration — prefer managing registrations through the Flask UI after migration.
