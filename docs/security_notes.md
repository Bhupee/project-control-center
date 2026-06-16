# Security Notes

## MVP Safety Model

The Project Control Center MVP is strictly **read-only** with respect to registered projects.

### What the app does NOT do

- Edit, delete, rename, move, or create files in registered project folders.
- Run `git commit`, `git push`, `git pull`, `git reset`, `git clean`, or any write git command.
- Execute shell commands, scripts, or build tools.
- Expose `.env` files or any file matching protected patterns.
- Expose passwords, tokens, credentials, or API keys.
- Scan ignored folders (e.g., `node_modules`, `.venv`).
- Open binary files or files over the configured size limit.
- Expose the app publicly by default (binds to `127.0.0.1` only).

### Protected file patterns

The following file patterns are hidden by default — name and metadata are shown, but content is never displayed:

- `.env`, `.env.*`
- `*.pem`, `*.key`, `*.p12`, `*.pfx`
- `id_rsa`, `id_ed25519`
- `credentials.json`, `service-account.json`
- `secrets.*`, `*secret*`, `*password*`, `*token*`
- `*.sqlite`, `*.db`

These patterns are configurable from the Settings page. Changes only affect what this app displays — no project files are modified.

### Path traversal prevention

All file requests are validated in `app/security.py:safe_join()`. Any request that would resolve outside the registered project root (e.g., `../../etc/passwd`) is rejected before the filesystem is accessed.

### Secret masking

Git remote URLs that contain embedded credentials (e.g., `https://user:token@github.com/`) are automatically redacted before display.

### No authentication

The app has no authentication in the MVP. This is safe because:

- It binds to `127.0.0.1` (loopback only) by default.
- Only users with local machine access can reach it.

If LAN access is required, see `docs/mobile_lan_access.md` for risks and mitigations.

Authentication is listed as future scope in `docs/future_scope.md`.
