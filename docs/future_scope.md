# Future Scope

Features planned or considered **after** the current MVP. None of these are implemented in Phases 3–10 unless noted otherwise.

## Performance and configuration

| Feature | Description |
|---------|-------------|
| **scan_cache table** | Persist filesystem scan/tree/summary results in SQLite for large projects |
| **Settings UI** | Web page backed by `settings` table (app title, limits, theme) |
| **Local Mermaid bundle** | Ship Mermaid JS locally instead of CDN for offline mindmap preview |

## External tool integrations

| Feature | Description |
|---------|-------------|
| **Repomix integration** | Export or ingest codebase bundles for AI/context tools |
| **OpenGrok / Sourcebot** | Link or embed external code search indexes |

## Hardware / domain viewers

| Feature | Description |
|---------|-------------|
| **PlatformIO status** | Board/env build status from `.pio` metadata |
| **MQTT topic viewer** | Read-only MQTT broker/topic inspection |
| **Modbus register map viewer** | Parse and display register maps from project configs |
| **BOM viewer** | Bill-of-materials from KiCad or CSV metadata |

## Intelligence and access

| Feature | Description |
|---------|-------------|
| **AI summaries** | LLM-generated project summaries (with strict read-only inputs) |
| **Authentication** | Login, roles, API tokens for LAN or remote access |
| **systemd service** | Unit file and docs for running as a system service on Ubuntu |
| **PWA / mobile improvement** | Responsive polish, installable PWA, touch-friendly navigation |

## Explicitly out of scope for MVP

- File editing, deletion, or Git write operations in the UI
- FastAPI migration (Flask remains the stack)
- Node.js / npm as normal runtime (`legacy_node_mvp/` is reference only)
- Public internet deployment without auth

## Recommended order (post-MVP)

1. Settings UI + scan cache (quality-of-life for daily use)
2. Local Mermaid bundle (remove CDN dependency)
3. systemd service + hardened LAN docs
4. Authentication before any non-local exposure
5. Domain-specific viewers (PlatformIO, MQTT, Modbus, BOM) as needed per project type

See [docs/phase10_final_report.md](phase10_final_report.md) for MVP readiness status.
