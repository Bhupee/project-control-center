# Phase 9 Report — Mermaid Project Mindmap

# Summary

Phase 9 adds a **metadata-only Mermaid mindmap** for each registered project. A new service composes diagram text from summary, scanner, task, and git services without reading file contents in the mindmap layer. Routes `GET /projects/{id}/mindmap` and `GET /projects/{id}/mindmap/export` render the diagram page and download `.mmd` exports saved only under `data/exports/mindmaps/`.

Copy Mermaid source, optional CDN-based render preview, links to project detail and summary. No edit/delete/rename/move controls. **152/152 pytest tests passing.**

# Changed Files

| File | Change |
|------|--------|
| `app/config.py` | Added `MINDMAP_EXPORT_DIR` |
| `app/services/mindmap_service.py` | **New** — generate/export mindmap |
| `app/routes/dashboard.py` | Mindmap and export routes |
| `app/templates/project_mindmap.html` | **New** — viewer page |
| `app/templates/project_detail.html` | Mindmap link |
| `app/templates/project_summary.html` | Mindmap link |
| `public/phase3.css` | Mindmap page styles |
| `.gitignore` | Ignore `data/exports/` |
| `tests/test_mindmap_service.py` | **New** — 20 tests |
| `README.md`, `docs/architecture.md` | Documented mindmap |

# New Routes

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/projects/{id}/mindmap` | Mermaid mindmap page |
| GET | `/projects/{id}/mindmap/export` | Download and save `.mmd` export |

# Services Modified

**`generate_mindmap_for_project(project)`** — builds Mermaid `mindmap` text with:
- Project name, type, path status
- Technologies (from `summary_service`)
- Top-level folders (from `build_file_tree`)
- Important and documentation files (metadata names only)
- TODO/FIXME/BUG/HACK/NOTE counts
- Git branch and clean/dirty status
- Risk indicators

**`export_mindmap_to_file(project, source)`** — writes to `data/exports/mindmaps/{slug}.mmd` with sanitized filename and path containment check.

# Tests Added

`tests/test_mindmap_service.py` (20):
- Route exists, Mermaid source generated
- Project name, technologies, important files, task counts, git, risks present
- Protected secrets not exposed
- Export saved under exports dir; unsafe names sanitized
- Missing path handled; no forbidden buttons
- Copy/export UI and navigation links

# Test Results

```
152 passed in 2.11s
```

# Security Review

- Mindmap service uses metadata from existing services; no direct file content reads in mindmap layer
- Protected file contents never included — only basenames from scan/summary metadata
- `mask_secrets()` applied to all Mermaid node labels
- Git remote URLs omitted from diagram (branch/state only)
- Exports written only to `data/exports/mindmaps/`, never registered project folders
- Export filenames sanitized; `is_path_inside_root()` validates export path
- Mermaid render uses `securityLevel: strict` via CDN (optional, user-triggered)
- No edit/delete/rename/move/upload UI

# Architecture Impact

Extends Flask dashboard with a new read-only visualization layer. Reuses `summary_service`, `scanner_service`, `task_extraction`, and `git_service` without new pip dependencies or FastAPI migration. Export directory is app-local under `data/`.

# Known Issues

- Technology detection still relies on summary heuristics that read some config files
- Mermaid preview requires CDN (jsdelivr); works offline with source textarea only
- Large projects may produce wide diagrams (no node limit on risk text beyond 8 items)
- Re-export overwrites same slug filename

# Recommendation for Phase 10

Implement **scan cache** or **settings UI**:

1. `scan_cache` table to persist tree/summary/mindmap inputs for large projects
2. Settings page for app title, export directory display, preview limits
3. Optional local Mermaid bundle to remove CDN dependency

Wait for approval before Phase 10.
