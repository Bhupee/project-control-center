# Project Control Center

## Cursor Cloud specific instructions

### Service overview
- Single service: a Node.js + Express server (`server.js`) that serves both the REST API and the static SPA in `public/`. There is no database, no build step, and no frontend framework.
- Default port is `3030` (override with the `PORT` env var). The frontend loads Mermaid.js from a CDN, so mindmap rendering requires internet access; everything else works offline.

### Run / build / lint / test
- Dev server: `npm run dev` (`node --watch server.js`, auto-reloads on file changes). Production-style start is `npm start`. See `package.json`.
- There is no build step (vanilla HTML/CSS/JS, served as-is).
- There is **no lint config and no automated test suite** in this repo, so there is nothing to run for those. Verify changes manually by hitting the API (e.g. `curl http://localhost:3030/api/projects`) or via the browser UI.

### Non-obvious behavior
- The project registry persists to `registry.json` at the repo root, which is git-ignored and created at runtime on first register/delete. It is seeded from the demo fixtures in `sample-data.js`.
- For a registered project, the API scans the real filesystem only when its `path` exists on disk; otherwise it falls back to the sample fixture data (the demo projects use fake paths and therefore always show fixtures).
