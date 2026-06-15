# Project Control Center

A **local, read-only web dashboard** for managing and visualising your software projects. Register project folders, browse their file trees, surface TODO/FIXME/BUG annotations, view Git status, read auto-generated summaries, and inspect Mermaid mindmaps — all from one tab.

> **MVP constraints:** strictly read-only. No file editing, no file deletion, no Git push/pull/commit, no public hosting.

---

## Features

- **Project registry** — register projects by name + path; persisted locally in `registry.json`
- **File tree** — collapsible tree with search and "important files only" filter
- **TODO scanner** — extracts `TODO`, `FIXME`, `BUG`, `HACK` comments with severity colour-coding
- **Git status** — current branch, ahead/behind counts, working-tree diff, recent commits
- **Project summary** — stats (files, LOC, todos, bugs), prose overview, and a breakdown chart
- **Mermaid mindmap** — auto-rendered project structure mindmap with copyable source

When a registered project path exists on disk, the dashboard scans the real filesystem.
For built-in demo projects (and unreachable paths), it uses sample fixture data.

---

## Quick start

```bash
npm install
npm start
# open http://localhost:3030
```

The server listens on `0.0.0.0:3030` by default, so you can also open it from any other device on the same LAN at `http://<your-machine-ip>:3030`.

---

## Tech

- **Backend:** Node.js + Express (no database — JSON file registry)
- **Frontend:** Vanilla HTML/CSS/JS (no build step, no framework)
- **Charts:** Mermaid.js (loaded from CDN)

---

## API

| Method | Endpoint                          | Description                       |
| ------ | --------------------------------- | --------------------------------- |
| GET    | `/api/projects`                   | List all registered projects      |
| POST   | `/api/projects`                   | Register a new project            |
| DELETE | `/api/projects/:id`               | Remove a project from the registry |
| GET    | `/api/projects/:id`               | Project metadata                  |
| GET    | `/api/projects/:id/tree`          | Folder tree                       |
| GET    | `/api/projects/:id/todos`         | TODO/FIXME/BUG annotations        |
| GET    | `/api/projects/:id/git`           | Git status & recent commits       |
| GET    | `/api/projects/:id/summary`       | Stats + prose summary             |
| GET    | `/api/projects/:id/mindmap`       | Mermaid mindmap source            |

---

## Project structure

```
project-control-center/
├── server.js          # Express app + API routes
├── sample-data.js     # Built-in demo project fixtures
├── public/
│   ├── index.html     # SPA shell
│   ├── style.css      # Dark theme styling
│   └── app.js         # Frontend logic & Mermaid rendering
├── package.json
└── README.md
```
