# Legacy Node.js MVP (deprecated)

This directory contains the **original Node.js/Express MVP** from the initial repository commit.

It is **not used** by the current Flask application. Do not run `npm start` for normal use.

## Normal runtime

```bash
python3 run.py
# open http://localhost:3030
```

## Why kept

Preserved for reference only. Project registration now uses **SQLite** (`data/project_control_center.db`).

Legacy `registry.json` at the repo root may still be imported once into SQLite on first startup.
