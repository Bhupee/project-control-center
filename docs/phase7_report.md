# Phase 7 Report — File Tree Viewer

# Summary

Phase 7 adds a read-only **File Tree Viewer** to the Flask + SQLite stack. The scanner service now builds a nested metadata-only tree with protected, important, and large file badges. A new route `GET /projects/{id}/tree` renders a collapsible tree with filename search and important-files-only filter.

No file viewer exists in the current stack — files show metadata only with no unsafe open/download links. **110/110 pytest tests passing.**

# Changed Files

| File | Change |
|------|--------|
| `app/services/scanner_service.py` | Added `build_file_tree()` |
| `app/services/file_utils.py` | Extended ignored/protected rules, `is_important_file()` |
| `app/config.py` | Expanded `IGNORED_FOLDERS`, `PROTECTED_PATTERNS` |
| `app/routes/dashboard.py` | Added `GET /projects/{id}/tree` |
| `app/templates/file_tree.html` | **New** — tree page with filters |
| `app/templates/partials/tree_node.html` | **New** — recursive tree macro |
| `app/templates/dashboard.html` | Tree link per project |
| `app/templates/project_detail.html` | View File Tree link |
| `public/phase3.css` | Tree styles and badges |
| `tests/test_file_tree.py` | **New** — 11 tests |
| `tests/test_routes.py` | Dashboard/detail tree link tests |
| `docs/architecture.md` | File tree documented |

# New Routes

| Method | Route | Description |
|--------|-------|-------------|
| GET | `/projects/{id}/tree` | Read-only file tree viewer |

# Services Modified

**`build_file_tree(root: Path)`** returns:
- `path_exists`, `path_status`, `error`
- `tree` — nested nodes with name, relative_path, type, size, modified_at, protected, important, large, symlink flags, children
- `stats` — file/folder/protected/important/large counts

Metadata-only walk; symlinks shown but not followed; unsafe symlinks flagged.

# Tests Added

`tests/test_file_tree.py` (11):
- Tree structure, ignored folders, protected/important/large markers
- Missing path, unsafe symlink, permission denied
- Route renders, missing path message, no forbidden buttons

# Test Results

```
110 passed in 1.51s
```

# Security Review

- Tree generation reads metadata only (stat/lstat) — no file contents
- Path containment via `is_path_inside_root()`
- Symlinks detected before resolve; unsafe external targets flagged, not followed
- Protected patterns expanded (`.env.*`, `*secret*`, `*.db`, etc.)
- No edit/delete/rename/move/download UI
- No file viewer links (not implemented safely in Flask stack)

# Architecture Impact

Extends Phase 6.5 `scanner_service` without new dependencies or FastAPI migration. Projects still loaded from SQLite via `load_registry()`. Reuses `file_utils` and `security` modules consistently across search, summary, and tree.

# Known Issues

- Client-side filter is filename-only (no full-path regex)
- Important-only filter hides non-important directories even when they contain matches
- `TREE_MAX_DEPTH` capped at 16 levels
- Very large projects may be slow (no scan cache yet)
- Dot-directories not in ignore list may appear (e.g. `.github`)

# Recommendation for Phase 8

Implement **secure file viewer** (read-only preview):

1. Add `GET /projects/{id}/file?path=` with `resolve_safe_path()` validation
2. Reuse `read_text_preview()` and secret masking
3. Link tree file rows to viewer only for safe, non-protected text files
4. Optional: persist trees in `scan_cache` table for performance

Do not add file editing, Git writes, or mindmap in Phase 8 unless explicitly scoped.
