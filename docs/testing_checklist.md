# Testing Checklist

## Automated Tests

```bash
pytest -v
```

## Manual Verification

### Dashboard
- [ ] App starts at http://127.0.0.1:8000
- [ ] Sample projects appear on first run
- [ ] No Delete/Edit/Rename/Move project buttons visible
- [ ] Rescan button works

### Projects
- [ ] Add project form validates required fields
- [ ] Missing path shows warning on dashboard
- [ ] Manage Registration Metadata saves to SQLite only
- [ ] Project detail shows Git status, tasks, important files

### File Tree & Viewer
- [ ] Collapsible tree renders
- [ ] Important files highlighted
- [ ] Protected files show lock indicator, no content
- [ ] Safe text files preview with line numbers
- [ ] Large/binary files show warning, no content
- [ ] Markdown files show preview

### Tasks
- [ ] Global tasks page lists TODO/FIXME/BUG markers
- [ ] Filters by project, type, marker, priority work

### Search
- [ ] Project name search works
- [ ] Filename search works
- [ ] Content search works
- [ ] Protected files not searched

### Summary & Mindmap
- [ ] Technology detection shown
- [ ] Risk indicators listed
- [ ] Mermaid mindmap renders
- [ ] Export saves `.mmd` to `data/exports/mindmaps/`

### Settings
- [ ] Ignore patterns configurable
- [ ] Protected patterns configurable
- [ ] Max preview size configurable

### Safety
- [ ] No file write UI elements anywhere
- [ ] No Git write UI elements anywhere
- [ ] Path traversal blocked
