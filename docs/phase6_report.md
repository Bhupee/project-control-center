# Phase 6 Report — Project Summary

# Summary

Phase 6 adds a read-only **Project Summary** feature to the Flask-based Project Control Center. Each registered project can be inspected at `GET /projects/{id}/summary`, showing filesystem stats, git status, task marker counts, detected technologies, important/protected file metadata, recent modifications, and risk indicators.

The summary is generated on demand by orchestrating existing services (`scanner_service`, `task_extraction`, `git_service`) plus new summary logic. No file contents from protected paths are displayed. The dashboard includes a single **Summary** link per project row — no extra widgets or clutter.

All **84 pytest tests pass**.

# Changed Files

| File | Change |
|------|--------|
| `app/config.py` | Added `IMPORTANT_FILES`, `LARGE_FILE_THRESHOLD_BYTES`, `RISK_MARKER_THRESHOLD` |
| `app/services/scanner_service.py` | **New** — metadata-only project scan |
| `app/services/summary_service.py` | **New** — summary generation, tech/risk detection |
| `app/routes/dashboard.py` | Added `GET /projects/{id}/summary` route |
| `app/templates/project_summary.html` | **New** — summary page template |
| `app/templates/dashboard.html` | Added Summary link in project table |
| `app/templates/project_detail.html` | Added Project summary toolbar link |
| `public/phase3.css` | Summary page styles |
| `tests/test_summary_service.py` | **New** — 9 service tests |
| `tests/test_routes.py` | 4 summary route tests |
| `docs/phase6_report.md` | This report |

# New Routes

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/projects/{id}/summary` | Project summary page |

# Services Added/Modified

**Added: `scanner_service.scan_project(root)`**
- Walks project tree (respects ignored folders, path containment)
- Returns file/folder counts, important files, protected file metadata, recent files, large files
- Never reads file contents

**Added: `summary_service.generate_summary_for_project(project)`**
- Combines scanner, task extraction, and git status
- `detect_technologies()` — file-based detection for FastAPI, Python, PlatformIO, ESP32, Arduino, Android, Docker, Docker Compose, WordPress, Node, React, Kotlin, Java, MQTT, Modbus, KiCad
- `detect_important_files()` — README, requirements, platformio.ini, Docker files, Gradle, config files
- `detect_risk_indicators()` — no README, no tests, many markers, dirty git, protected/large files, missing setup, missing `.env.example`

# Tests Added

**`tests/test_summary_service.py` (9 tests)**
- Technology detection
- Important file detection
- Risk detection (README, tests, markers, git, protected, `.env.example`)
- Missing project path
- Empty project
- Protected file handling (metadata only, no secrets)
- Full summary generation
- Mock git integration
- Large file risk

**`tests/test_routes.py` (4 tests)**
- Dashboard summary link present
- Summary route 404 for unknown project
- Summary page renders expected sections
- Protected file secrets not exposed in HTML

# Test Results

```
84 passed in 0.47s
```

# Security Review

- **Read-only:** summary performs metadata scans and bounded safe-text reads for technology detection only
- **Protected files:** counted and listed by path/size/mtime; contents never displayed
- **Dotfiles:** only protected dotfiles (e.g. `.env`) included in scan metadata
- **Secrets:** no protected file contents in templates; git URLs already masked by `git_service`
- **Path traversal:** `is_path_inside_root()` enforced during scans
- **No write/edit/delete/rename** UI elements on summary page

# Architecture Impact

Phase 6 follows the established Flask blueprint pattern (routes in `dashboard.py`, logic in `services/`, Jinja templates). The new `scanner_service` is shared infrastructure reusable by future phases (file tree, mindmap). Summary composes Phase 3 task extraction, Phase 4 git service, and Phase 5 security helpers without duplicating walk logic from search.

Registry remains JSON-backed via `app/registry.py`. No database migration required.

# Known Issues

- Technology detection uses heuristics; may produce false positives/negatives on unusual layouts
- `folder_count` counts subdirectories discovered during walk, not nested depth totals
- Large-file threshold fixed at 5 MB (configurable in `config.py`)
- On-demand scans may be slow on very large projects (acceptable for MVP)

# Technical Debt

- Scanner walk logic overlaps partially with `search_service` — could be unified into a shared `project_walk` helper
- `load_registry()` called directly in routes; test overrides require patching
- No scan result caching (re-computed on every summary page load)
- Technology detection reads up to 25 Python files for FastAPI — could be optimized

# Recommendations for Phase 7

1. **File tree viewer** — reuse `scanner_service` tree output (extend scanner to return tree structure)
2. **Scan caching** — optional in-memory or JSON cache keyed by project id + mtime
3. **Shared walk utility** — deduplicate filesystem traversal across search, scanner, and task extraction
4. **Summary export** — read-only PDF/markdown export of summary metadata (no AI)
5. **Dashboard cards** — optional compact summary stats on dashboard without full page navigation
