# Testing Checklist

## Automated Tests

Run:

```bash
pytest
# or
make test
```

### Coverage

- [x] Protected file detection (`test_security.py`)
- [x] Path traversal blocked (`test_security.py`)
- [x] Secret masking in strings (`test_security.py`)
- [x] Ignored folders skipped (`test_scanner_service.py`)
- [x] File/folder count accurate (`test_scanner_service.py`)
- [x] Important files detected (`test_scanner_service.py`)
- [x] Missing path handled gracefully (`test_scanner_service.py`)
- [x] Safe text file preview (`test_file_service.py`)
- [x] Protected file content hidden (`test_file_service.py`)
- [x] Binary file not previewed (`test_file_service.py`)
- [x] Large file blocked (`test_file_service.py`)
- [x] TODO/FIXME/BUG extraction (`test_task_service.py`)
- [x] Priority detection (`test_task_service.py`)
- [x] Non-Git folder handled (`test_git_service.py`)
- [x] Git unavailable mocked (`test_git_service.py`)
- [x] Remote URL token masked (`test_git_service.py`)
- [x] Technology detection (`test_summary_service.py`)
- [x] Risk indicators (`test_summary_service.py`)
- [x] Mermaid generation (`test_mindmap_service.py`)
- [x] Filename search (`test_search_service.py`)
- [x] Content search (`test_search_service.py`)
- [x] Protected files skipped in search (`test_search_service.py`)

## Manual Checks

### App Start

- [ ] `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` starts without errors
- [ ] `http://127.0.0.1:8000` loads the dashboard

### Dashboard

- [ ] Sample projects appear on first run
- [ ] Dashboard shows project cards/table
- [ ] No Delete/Edit/Rename/Move buttons visible

### File Tree

- [ ] File tree loads for sample projects
- [ ] Protected files show lock icon and no content link
- [ ] Important files show star icon
- [ ] Filter/search works

### File Viewer

- [ ] Safe text files display correctly
- [ ] Protected files show warning, no content
- [ ] Binary files show metadata only
- [ ] Large files show warning

### Tasks

- [ ] TODO/FIXME/BUG items extracted from sample projects
- [ ] Filter by marker works
- [ ] Filter by priority works

### Git Status

- [ ] Project detail shows Git info for git repos
- [ ] Non-git folders show graceful message

### Summary

- [ ] Technologies detected correctly
- [ ] Risk indicators shown
- [ ] LOC estimate displayed

### Mindmap

- [ ] Mermaid mindmap renders in browser
- [ ] Export .mmd button works
- [ ] Copy source button works

### Search

- [ ] Filename search returns results
- [ ] Content search returns results
- [ ] Protected files not included in results

### Settings

- [ ] Settings page loads
- [ ] Ignored folders can be updated
- [ ] Protected patterns can be updated
- [ ] Changes take effect on next scan
