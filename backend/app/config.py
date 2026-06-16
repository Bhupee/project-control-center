"""Application configuration via pydantic-settings.

All values can be overridden with environment variables (case-insensitive)
or via a .env file placed in the working directory.
"""
from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Server ────────────────────────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False

    # ── Database ──────────────────────────────────────────────────────────────
    db_path: Path = Path("data/projects.db")

    # ── CORS ──────────────────────────────────────────────────────────────────
    # Stored as a comma-separated string so pydantic-settings can read it
    # from a plain env var (e.g. CORS_ORIGINS=http://localhost:8000,*).
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"

    # ── Rate limiting ─────────────────────────────────────────────────────────
    rate_limit_default: str = "200/minute"
    rate_limit_write: str = "30/minute"

    # ── Filesystem scanner ────────────────────────────────────────────────────
    scanner_max_depth: int = 6
    scanner_max_files: int = 2000

    # ── File viewer ───────────────────────────────────────────────────────────
    # Maximum file size (bytes) that will be read and returned as preview text.
    file_max_preview_bytes: int = 1_048_576  # 1 MB

    # ── Application metadata ──────────────────────────────────────────────────
    app_name: str = "Project Control Center"
    app_version: str = "2.0.0"

    @property
    def cors_origins_list(self) -> list[str]:
        """Return cors_origins as a list, splitting on commas."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
