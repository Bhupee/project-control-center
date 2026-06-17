# Security Notes

Final security model for the Project Control Center MVP (Phases 3–10). Run `make audit` for automated checks.

## Read-only toward project folders

The application does **not**:

- Edit, delete, rename, move, or create files inside registered project paths
- Run Git write commands (`commit`, `push`, `pull`, `reset`, `clean`, `checkout`, etc.)
- Execute arbitrary shell commands in project folders (only allowlisted read-only `git` subcommands)
- Expose file upload endpoints

Verified in: `app/services/git_service.py` (`FORBIDDEN_GIT_COMMANDS`), route inventory (`docs/routes.md`), UI tests (`tests/test_security_audit.py`).

## Registration metadata (SQLite only)

**Add Project Registration** and **Manage Project Registration Metadata** write **only** to `data/project_control_center.db`. They never modify files inside registered project paths.

There is no UI or API to delete, remove, rename, or move projects or project files.

## Protected files

Files matching protected patterns show **metadata only** (name, size, modified date) in tree and summary. **Content is never previewed or searched.**

Patterns include: `.env`, `.env.*`, `*secret*`, `*password*`, `*token*`, `*.pem`, `*.key`, `*.db`, lockfiles, SSH keys, credentials JSON.

Implementation: `app/services/file_utils.py` (`is_protected_file`, `PROTECTED_PATTERNS`).

## File viewer

- Allowlisted extensions only (`PREVIEW_EXTENSIONS` in `app/config.py`)
- Max size 1 MB (`MAX_FILE_VIEWER_BYTES`)
- Binary and non-UTF-8 rejected
- Path traversal blocked via `resolve_safe_project_file()`
- Symlinks resolving outside project root blocked
- Secrets masked in displayed lines (`mask_secrets()`)

## Path traversal and symlinks

- `normalize_relative_path()` rejects `..` segments
- `resolve_safe_project_file()` rejects absolute paths
- `is_path_inside_root()` used in scanner and export paths
- Tree flags `symlink_unsafe` for links escaping the project root

## Secret masking

Applied in:

| Surface | Mechanism |
|---------|-----------|
| Git remotes | `mask_remote_url()` |
| Search snippets | `mask_secrets()` |
| File preview | `mask_secrets()` on line text |
| Mindmap labels | `_sanitize_mermaid_label()` + `mask_secrets()` |

## Exports

Mindmap `.mmd` files are written **only** under:

```
data/exports/mindmaps/
```

Export filenames are sanitized from project slug. Path containment verified before write. Registered project folders are never write targets.

## Network exposure

- Default bind: `0.0.0.0:3030` via `run.py` / `make run`
- **No authentication** in MVP
- Use on trusted LAN only; see [mobile_lan_access.md](mobile_lan_access.md)

## Ignored folders

Scanner skips `.git`, `node_modules`, `.venv`, `__pycache__`, build/cache dirs (`IGNORED_FOLDERS` in config).

## Legacy Node.js MVP

`legacy_node_mvp/` is **not** the normal runtime. The Flask app does not depend on Node/npm. Do not expose the legacy Express server alongside the MVP without separate security review.

## Legacy registry.json

One-time import into SQLite when DB is empty. Not the runtime source of truth. Prefer Flask registration UI after migration.

## Manual verification

Use [testing_checklist.md](testing_checklist.md) before release. Automated: `make test` and `make audit`.

## Reporting issues

If you find a path that exposes protected content or writes to project folders, treat it as a security bug and fix before deployment.
