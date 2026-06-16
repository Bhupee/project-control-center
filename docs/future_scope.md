# Future Scope

The following features are planned for future versions. They are NOT available in the MVP.

## AI / Productivity

- **AI project summaries** — use an LLM to generate a prose summary from the file tree and README.
- **Cursor prompt generator** — generate a Cursor-optimised prompt from project structure (via Repomix).
- **Markmap export** — export mindmaps in Markmap format in addition to Mermaid.

## Integrations

- **Repomix** — convert a project to a single AI-friendly file for LLM context.
- **OpenGrok** — link from file viewer to a local OpenGrok cross-reference search.
- **Sourcebot** — multi-repo AI-powered code search and Q&A.
- **Gitea / GitHub** — show open issues, pull requests, and CI status.
- **Plane / OpenProject** — import TODO/FIXME/BUG items as project tasks.
- **PlatformIO** — show ESP32 build status and library info.
- **MQTT** — browse topic definitions; optionally read live values.
- **Modbus** — parse and display register maps.

## Visual Tools

- **React Flow visual editor** — interactive project dependency graph (if needed later).
- **BOM viewer** — Bill of Materials viewer for hardware projects.
- **PDF reports** — export project summaries as PDF.

## Task Management

- **Task status / Kanban** — mark TODO items as in-progress or done (stored in DB only).
- **GitHub/Gitea sync** — sync TODO items to/from issues.

## Developer Experience

- **Authentication** — simple token-based auth for LAN/multi-user access.
- **systemd service** — run as a background service on Ubuntu.
- **PWA/mobile improvements** — offline support, app manifest.
- **Docker image** — pre-built Docker image for easy deployment.

## Notes

All integrations in `app/integrations/` are currently placeholder stubs with docstrings only.
See each file for planned features and relevant links.
