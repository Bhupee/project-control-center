# Manual Testing Checklist

Use this checklist before tagging an MVP release or after major changes. Run on **Ubuntu** (or your target OS) with real project folders when possible.

## Setup

- [ ] `make install` or `pip install -r requirements.txt` succeeds
- [ ] `make test` — all pytest tests pass
- [ ] `make run` — app starts on `http://localhost:3030` without errors

## Database and registration

- [ ] `make clean-db` removes `data/project_control_center.db`
- [ ] After restart, sample/demo projects load (or `registry.json` imports once)
- [ ] **Add Project Registration** — form saves new project to SQLite only
- [ ] **Manage Project Registration Metadata** — updates name/type/tags/active; path unchanged
- [ ] Inactive project excluded from dashboard scans

## Dashboard and project pages

- [ ] Dashboard shows registered projects, task counts, git badges
- [ ] Project detail shows markers, git section, navigation links
- [ ] No **Delete**, **Remove**, **Rename**, **Move**, or **Edit file** buttons anywhere

## File tree and viewer

- [ ] File tree loads with folders, badges (protected, important, large)
- [ ] Previewable files link to file viewer; protected files do not
- [ ] File viewer shows line numbers for safe text files
- [ ] `.env` / protected file — blocked message, **no secret contents**
- [ ] Path traversal (`../`) blocked in file viewer URL

## Tasks, git, search

- [ ] Global and per-project tasks pages list TODO/FIXME markers
- [ ] Git status shows branch, clean/dirty; remote URLs masked
- [ ] Search returns project, filename, content, and task results
- [ ] Search snippets do not expose raw secrets from `.env`

## Summary and mindmap

- [ ] Project summary shows technologies, risks, important files (metadata)
- [ ] Mindmap page shows Mermaid source
- [ ] **Copy Mermaid source** works
- [ ] **Download .mmd** saves under `data/exports/mindmaps/` (not project folder)

## Mobile / LAN (optional)

- [ ] From phone on same Wi‑Fi: open `http://<host-ip>:3030`
- [ ] Pages usable on mobile browser (read-only inspection)
- [ ] Understand: **no authentication** — LAN use is at your own risk

See [docs/mobile_lan_access.md](mobile_lan_access.md).

## Security spot checks

- [ ] Registered project files unchanged after browsing (no writes to project dirs)
- [ ] `legacy_node_mvp/` not required for normal `make run`
- [ ] `make audit` passes

## Sign-off

| Field | Value |
|-------|-------|
| Tester | |
| Date | |
| OS / Python | |
| Commit / branch | |
| Result | Pass / Fail |
| Notes | |
