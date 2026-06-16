# Phase 6.5 Report — SQLite Migration & Architecture Correction

# Summary

Phase 6.5 removes the legacy Node.js/`registry.json` runtime dependency and migrates project registration to **SQLite**. The Flask app (Phases 3–6) is unchanged in behaviour; routes and templates continue to work with projects loaded from `data/project_control_center.db`.

Legacy Node MVP files moved to `legacy_node_mvp/`. `registry.json` remains as an optional one-time import source. New registration routes allow adding and managing metadata only.

**97/97 pytest tests passing.**

# Changed Files

| File | Change |
|------|--------|
| `app/models.py` | **New** — Project, Setting models |
| `app/database.py` | **New** — engine, bootstrap, legacy import |
| `app/registry.py` | Rewritten for SQLite CRUD |
| `app/config.py` | DB paths, SAMPLE_PROJECTS moved here |
| `app/__init__.py` | DB init, projects blueprint, context processor |
| `app/routes/projects.py` | **New** — add/manage registration routes |
| `app/templates/add_project.html` | **New** |
| `app/templates/manage_project.html` | **New** |
| `app/templates/base.html` | Add registration nav link |
| `app/templates/project_detail.html` | Manage metadata link |
| `public/phase3.css` | Form and flash styles |
| `requirements.txt` | Added SQLAlchemy |
| `README.md` | Flask + SQLite docs, no npm |
| `docs/architecture.md` | **New** |
| `docs/security_notes.md` | **New** |
| `tests/conftest.py` | Isolated SQLite fixtures |
| `tests/test_database.py` | **New** |
| `tests/test_project_registration.py` | **New** |
| `tests/test_routes.py` | Updated for SQLite fixtures |
| `legacy_node_mvp/` | Moved Node MVP files |
| `data/.gitkeep` | DB directory |
| `.gitignore` | Ignore `data/*.db` |

# Database Schema

**`projects`:** id, slug, name, path, project_type, description, tags (JSON), created_at, updated_at, last_scanned_at, is_active

**`settings`:** id, key, value (includes `registry_json_imported`, `app_title`)

# Migration Behaviour

1. App starts → `configure_database()` → `bootstrap_database()`
2. If `projects` table empty and `registry.json` exists → import once, set `registry_json_imported=true`
3. Else if empty → seed `SAMPLE_PROJECTS` from config
4. `registry.json` is never deleted automatically
5. Services receive project dicts with `id` = slug (backward compatible)

# Routes Added

| Method | Route | Purpose |
|--------|-------|---------|
| GET | `/projects/add` | Add registration form |
| POST | `/projects/add` | Create registration |
| GET | `/projects/{id}/manage` | Manage metadata form |
| POST | `/projects/{id}/manage` | Save metadata (name, type, description, tags, is_active) |

# Tests Added

- `tests/test_database.py` (5) — init, seed, registry import, skip when populated
- `tests/test_project_registration.py` (6) — create, update, inactive, wording, no forbidden buttons
- `tests/test_routes.py` — updated to use isolated DB fixtures

# Test Results

```
97 passed in 1.19s
```

# Security Review

- Registration writes SQLite metadata only — path on manage page is read-only/disabled
- No delete/remove/rename/move/clone/archive UI
- Protected file rules unchanged
- Git remains read-only
- No project folder modifications

# Legacy Node Handling

Moved to `legacy_node_mvp/`:
- `server.js`, `sample-data.js`, `package.json`, `package-lock.json`
- `public/index.html`, `public/app.js` (SPA)

Flask retains `public/style.css` and `public/phase3.css`. README documents Python-only startup.

# Known Issues

- `scan_cache` table not yet implemented (on-demand scans remain)
- Settings table seeded minimally; no settings UI yet
- Integer DB `id` vs slug URL — slug used in all routes for compatibility
- Production `SECRET_KEY` is a dev placeholder

# Recommendation for Phase 7

Proceed with **file tree viewer** on current Flask + SQLite stack:

1. Extend `scanner_service` to return tree structure
2. Add `GET /projects/{id}/tree` route and template
3. Optionally add `scan_cache` persistence in a follow-up
4. No FastAPI migration required before Phase 7

Reset DB for clean testing: `rm -f data/project_control_center.db && python3 run.py`
