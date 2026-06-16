# Security Notes

## Read-Only MVP

This application is strictly read-only. It does not:

- Edit, delete, rename, or create files in registered projects
- Run Git write commands (commit, push, pull, reset, etc.)
- Execute shell commands in project folders
- Upload files to project folders

## Protected Files

Files matching protected patterns show metadata only. Content is never displayed.

Default patterns include:

- `.env`, `.env.*`
- `*.pem`, `*.key`, `*.p12`, `*.pfx`
- `id_rsa`, `id_ed25519`
- `credentials.json`, `service-account.json`
- `secrets.*`, `*secret*`, `*password*`, `*token*`
- `*.sqlite`, `*.db`

Warning shown: **"Protected file hidden for safety"**

## Path Traversal

All file access resolves paths relative to the project root. Requests like `../../etc/passwd` are rejected.

## Secret Masking

Git remote URLs and strings containing tokens/passwords are masked before display.

## Network Exposure

- Default: `127.0.0.1` (localhost only)
- LAN mode (`0.0.0.0`) must only be used on trusted networks
- No authentication in MVP — see `docs/future_scope.md`

## Settings Scope

Settings changes (ignore patterns, protected patterns, preview limits) affect only the Project Control Center app. They never modify registered project files.

## Ignored Folders

Scanner skips common build/cache directories (`.git`, `node_modules`, `.venv`, etc.) to avoid scanning large or irrelevant trees.
