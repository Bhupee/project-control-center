# Architecture Audit — Pre-Phase 7

> **Update (Phase 6.5):** SQLite migration complete. See [phase6_5_report.md](phase6_5_report.md) and [architecture.md](architecture.md). Items below describe the pre-6.5 state for historical reference.

**Date:** 2026-06-16  
**Branch reviewed:** `cursor/phase-6-project-summary-4830`  
**Scope:** Compare the current codebase against the original/target specification before Phase 7.

---

## Executive Answers

| Question | Answer |
|----------|--------|
| **1. Is `registry.json` still the source of truth?** | **Yes** — for the active Python/Flask application. |
| **2. Is SQLite fully implemented?** | **No** — no `database.py`, `models.py`, SQLAlchemy, or `.db` file exists on this branch. |
| **3. Is SQLite used for project registration?** | **No** — registration writes to `registry.json` only via the legacy Node server; the Flask app has no registration routes. |
| **4. Is `registry.py` still required?** | **Yes** — all Flask routes load projects through `load_registry()` in `app/registry.py`. |
| **5. Legacy components remaining?** | **Yes** — the original Node.js/Express MVP stack is still present alongside the Flask app. |

---

## Current Architecture

### Active runtime (Phases 3–6)

The implemented application is a **Flask + Jinja2 server-rendered app**, started via:

```bash
python3 run.py          # port 3030
# or: flask --app app run
```

| Layer | Technology | Notes |
|-------|------------|-------|
| Web framework | Flask 3.x | Blueprints: `dashboard`, `tasks`, `search` |
| Templates | Jinja2 | `app/templates/` |
| Static assets | `public/` | Reuses `style.css`, `phase3.css` from original MVP |
| Project storage | **`registry.json`** | Loaded by `app/registry.py` |
| Fallback data | Hardcoded `SAMPLE_PROJECTS` in `registry.py` | Used when `registry.json` absent |
| Tests | pytest (84 tests) | `tests/` |
| Services | Python modules | `task_extraction`, `git_service`, `search_service`, `scanner_service`, `summary_service`, `file_utils`, `security` |

### Flask routes (implemented)

| Route | Phase |
|-------|-------|
| `GET /` | 3–4 |
| `GET /projects/{id}` | 3–4 |
| `GET /projects/{id}/git` | 4 |
| `GET /tasks` | 3 |
| `GET /projects/{id}/tasks` | 3 |
| `GET /search` | 5 |
| `GET /projects/{id}/search` | 5 |
| `GET /projects/{id}/summary` | 6 |

There are **no Flask routes** for project registration, deletion, file tree, file viewer, mindmap, or settings.

### Data flow (current)

```
registry.json  ──►  app/registry.py::load_registry()
                           │
                           ▼
              Flask routes (dashboard / tasks / search)
                           │
                           ▼
              Services (on-demand filesystem scan)
                           │
                           ▼
              Jinja2 HTML response (read-only)
```

- No scan cache persistence
- No settings table
- No SQLite session or ORM
- `app.config["REGISTRY"]` is populated at startup but **routes call `load_registry()` directly**, so config override in tests does not affect route behaviour

---

## Original / Target Specification

Two specifications exist in the repository history:

### A. Initial MVP (`main` / `README.md`)

| Aspect | Specified |
|--------|-----------|
| Backend | Node.js + Express |
| Registry | `registry.json` |
| Frontend | Vanilla SPA (`public/index.html`, `public/app.js`) |
| Database | None |
| Entry point | `npm start` → `server.js` |

### B. Target architecture (`docs/architecture.md` on `cursor/python-fastapi-migration-1baa`)

| Aspect | Specified |
|--------|-----------|
| Backend | **FastAPI** |
| Registry | **SQLite `projects` table** (explicitly replaces `registry.json`) |
| Database | SQLite (`data/project_control_center.db`) |
| Models | SQLAlchemy: `Project`, `Setting`, `ScanCache` |
| Cache | Scan results in `scan_cache` table |
| Settings | App config in `settings` table |
| Frontend | Jinja2 templates + minimal static JS |
| Entry point | `uvicorn app.main:app` |

Phases 3–6 followed a **third path**: Flask + `registry.json`, incrementally adding Python services while **not** adopting SQLite or FastAPI.

---

## Deviations from Specification

| Area | Target spec | Current state | Severity |
|------|-------------|---------------|----------|
| Web framework | FastAPI | Flask | Medium |
| Project storage | SQLite | `registry.json` | **High** |
| Scan cache | SQLite `scan_cache` | None (on-demand rescan) | Medium |
| App settings | SQLite `settings` | Hardcoded in `app/config.py` | Low |
| Project registration | Web UI + DB | Node API only (`POST /api/projects`); Flask has no registration | **High** |
| File tree viewer | Implemented | Not in Flask app | Medium |
| Secure file viewer | Implemented | Not in Flask app | Medium |
| Mindmap | Mermaid page | Not in Flask app | Low (future scope) |
| README accuracy | Matches stack | Still describes Node.js MVP | **High** |
| Entry point | `uvicorn` / Python | Dual: `run.py` (Flask) and `npm start` (Node) | **High** |
| Sample projects | `sample_projects/` on disk | Hardcoded paths in `registry.py` | Medium |
| Integrations folder | Placeholder modules | Absent | Low |

---

## Legacy Components Remaining

These files are from the **original Node.js MVP** and are **not used** by the Flask application:

| File / directory | Purpose | Still referenced by |
|------------------|---------|---------------------|
| `server.js` | Express API + SPA host | `package.json` `"start"` script |
| `sample-data.js` | Demo trees, todos, git, summaries, mindmaps | `server.js` |
| `public/index.html` | SPA shell with tabs, modals, Mermaid | `server.js` catch-all route |
| `public/app.js` | SPA logic (~580 lines), calls `/api/*` | `public/index.html` |
| `public/style.css` | Dark theme (partially reused) | Flask static + SPA |
| `package.json` / `package-lock.json` | Node dependencies | `npm install`, `npm start` |
| `node_modules/` | Express, cors | Node runtime |

### Python legacy / unused code

| Item | Notes |
|------|-------|
| `app/registry.py::save_registry()` | Defined but **never called** from Python |
| `SAMPLE_REGISTRY_FILE` in `config.py` | Points to `app/sample_registry.json` which **does not exist** |
| `app.config["REGISTRY"]` | Set at startup but routes bypass it via `load_registry()` |

### Dual-stack risk

Running `npm start` and `python3 run.py` on the same port (3030) serves **different applications**:

- **Node:** SPA with register/delete, sample-data fallbacks, stub git/summary/mindmap
- **Flask:** Server-rendered pages with real git, tasks, search, summary services

Both read/write **`registry.json`** for project list, but only Node exposes registration API.

---

## Recommended Cleanup

### Priority 1 — Before Phase 7 (architecture alignment)

1. **Declare a single canonical runtime** — Flask/Python via `run.py` (or migrate to FastAPI as specified).
2. **Update `README.md`** — document actual stack, entry point, and route list.
3. **Remove or archive Node MVP** — `server.js`, `sample-data.js`, SPA files, or move to `legacy/` with a deprecation notice.
4. **Fix registry access pattern** — inject registry via Flask `g` or app factory; stop calling `load_registry()` in every route handler.
5. **Decide storage target** — either commit to SQLite migration or explicitly document JSON registry as interim choice.

### Priority 2 — SQLite migration (if following target spec)

1. Add `app/database.py`, `app/models.py` (Project, Setting, ScanCache).
2. Implement one-time import: `registry.json` → SQLite `projects` table.
3. Replace `load_registry()` / `get_project()` with DB session queries.
4. Add registration/manage routes (metadata-only writes to SQLite, not project folders).
5. Add `scan_cache` writes in scanner/summary services.

### Priority 3 — Framework consolidation

| Option | Pros | Cons |
|--------|------|------|
| **A. Stay on Flask, add SQLite** | Minimal rewrite of Phases 3–6 | Still deviates from FastAPI spec |
| **B. Migrate to FastAPI** | Matches `architecture.md`, reuse migration branch code | Larger effort; rewrite routes/templates |
| **C. Hybrid until Phase N** | Low immediate cost | Technical debt accumulates |

**Recommendation:** Option A for Phase 7 (file tree) if speed matters; plan Option B for a dedicated migration phase before integrations/AI.

### Priority 4 — Remove dead code

- Delete or implement `save_registry()` usage
- Create `app/sample_registry.json` or remove `SAMPLE_REGISTRY_FILE` reference
- Drop unused SPA registration UI if Node is removed
- Consolidate duplicated filesystem walk logic (`search_service`, `scanner_service`, `task_extraction`)

---

## Migration Effort Estimate

Estimates are **engineering scope**, not calendar time.

| Task | Scope | Relative effort |
|------|-------|-----------------|
| README + docs alignment | Update README, add `docs/architecture.md` to branch | **Small** |
| Remove Node legacy stack | Delete/archive 6 files, update `.gitignore`, remove `node_modules` dep | **Small** |
| Registry access refactor | Centralize project loading in Flask; fix test patching | **Small** |
| SQLite schema + seed | Port `models.py`, `database.py` from migration branch | **Medium** |
| `registry.json` → SQLite import | One-time script + update all routes/services | **Medium** |
| Registration UI (Flask) | Add/manage project forms, metadata-only CRUD | **Medium** |
| Scan cache layer | Persist scanner/summary results in `scan_cache` | **Medium** |
| Settings table + UI | Move `config.py` defaults to DB-backed settings | **Medium** |
| Flask → FastAPI port | Rewrite routes, dependency injection, template mounting | **Large** |
| Full spec parity (file tree, viewer, mindmap, integrations) | Remaining MVP features from migration branch | **Large** |

**Minimum viable alignment (Phases 7-ready on current stack):** Small + Small + Small = **~3 focused tasks**  
**Full target-spec alignment (FastAPI + SQLite + feature parity):** **Large overall** — comparable to re-integrating the `python-fastapi-migration-1baa` branch with Phases 3–6 service improvements

---

## Recommendation for Phase 7 Gate

**Do not start Phase 7 (file tree viewer) until one of the following is decided:**

1. **Path A — Continue Flask + JSON (explicit interim)**  
   Document JSON registry as intentional; remove Node legacy; proceed with file tree using `scanner_service`.

2. **Path B — SQLite migration first (recommended if target spec is binding)**  
   Implement SQLite project storage and registration before adding file tree, to avoid building viewer on legacy registry.

3. **Path C — FastAPI merge**  
   Cherry-pick or merge migration branch, then re-apply Phase 3–6 service enhancements on top.

**Suggested decision:** Path B if the `architecture.md` specification is authoritative; Path A if phased delivery prioritises features over storage migration.

---

## Appendix: File Inventory

### Python application (active)

```
app/
  __init__.py          Flask factory
  config.py            Constants (no DB)
  registry.py          JSON registry loader
  routes/              dashboard, tasks, search
  services/            business logic (7 modules)
  templates/           Jinja2 HTML
run.py                 Entry point
requirements.txt       Flask, pytest only
tests/                 84 pytest tests
docs/                  phase6_report.md, this audit
```

### Legacy Node application (inactive for Flask users)

```
server.js
sample-data.js
public/index.html
public/app.js
package.json
node_modules/
```

### Absent (specified but not present)

```
app/database.py
app/models.py
app/main.py            (FastAPI)
data/project_control_center.db
sample_projects/
app/integrations/
docs/architecture.md   (exists only on migration branch)
docs/security_notes.md
docs/future_scope.md
```
