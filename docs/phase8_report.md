# Phase 8 Report — Secure Read-Only File Viewer

# Summary

Phase 8 adds a **Secure Read-Only File Viewer** to the Flask + SQLite stack. A new route `GET /projects/{id}/file?path=` previews allowlisted text files with line numbers, optional safe markdown rendering, and secret masking. Path resolution rejects traversal, absolute paths, and unsafe symlinks. The file tree links only to previewable files; protected, binary, and oversized files show metadata only.

No edit, save, delete, rename, move, upload, or download actions. **132/132 pytest tests passing.**

# Changed Files

| File | Change |
|------|--------|
| `app/config.py` | Added `PREVIEW_EXTENSIONS`, `MAX_FILE_VIEWER_BYTES` (1 MB) |
| `app/services/security.py` | Added `resolve_safe_project_file()` |
| `app/services/file_service.py` | **New** — `build_file_preview()` |
| `app/services/file_utils.py` | Added `has_preview_extension()`, `is_previewable_metadata()` |
| `app/services/scanner_service.py` | Added `previewable` flag on tree nodes |
| `app/routes/dashboard.py` | Added `GET /projects/{id}/file` |
| `app/templates/file_viewer.html` | **New** — read-only viewer page |
| `app/templates/partials/tree_node.html` | Viewer links for previewable files |
| `app/templates/file_tree.html` | Pass `project_id` to tree macro |
| `public/phase3.css` | File viewer and tree link styles |
| `tests/test_file_viewer.py` | **New** — 18 tests |
| `tests/test_file_tree.py` | Tree previewable link test |
| `tests/test_routes.py` | File viewer route tests |
| `README.md`, `docs/architecture.md` | Documented file viewer |

# New Routes

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/projects/{id}/file?path=` | Read-only file preview with line numbers |

# Services Modified

**`resolve_safe_project_file(project_root, relative_path)`** — rejects absolute paths and `..`; blocks symlinks escaping project root.

**`build_file_preview(project_root, relative_path)`** returns:
- `name`, `relative_path`, `size`, `modified_at`, `extension`
- `is_text`, `is_markdown`, `line_count`, `lines` (numbered)
- `rendered_markdown` for `.md` (escaped HTML, no scripts/external assets)
- `error`, `warning`, `blocked` when preview denied

**`build_file_tree()`** — file nodes include `previewable` for safe tree links.

# Tests Added

`tests/test_file_viewer.py` (18):
- Safe text and markdown preview, line numbers
- Protected, binary, large, directory, missing file blocked
- Path traversal, absolute path, unsafe symlink blocked
- Secret masking in preview
- Tree links only for previewable files
- No forbidden action buttons; back-to-tree and copy-path UI

# Test Results

```
132 passed in 1.97s
```

# Security Review

- Preview limited to `PREVIEW_EXTENSIONS` and 1 MB max (`MAX_FILE_VIEWER_BYTES`)
- Protected patterns unchanged; protected file contents never shown
- `resolve_safe_project_file()` validates containment before read
- Symlinks resolved and rejected when target escapes project root
- Binary detection via NUL-byte heuristic; UTF-8 decode required
- `mask_secrets()` applied to all displayed text
- Markdown rendered with `html.escape()` — no raw HTML or script execution
- UI: back to tree, copy relative path only — no write/download controls
- No changes to registered project files on disk

# Architecture Impact

Extends Phase 7 tree viewer without new dependencies or FastAPI migration. Reuses `file_utils`, `security`, and SQLite registry patterns. File preview is on-demand (no scan cache). Tree metadata uses extension/size/protected checks without reading contents.

# Known Issues

- Previewable flag on tree nodes cannot detect binary content without opening files
- Markdown rendering is minimal (headers, bold, inline/code blocks only)
- Copy-path uses clipboard API with `prompt()` fallback
- Non-UTF-8 text files are rejected
- `.dat` and other non-allowlisted extensions never link from tree even if text

# Recommendation for Next Phase

Implement **scan cache** or **settings UI** (Phase 9 candidates):

1. Persist tree/scan results in `scan_cache` table for large projects
2. Optional user settings for preview size limit and theme
3. Defer mindmap/AI/integrations until core inspection workflow is stable

Wait for approval before next phase.
