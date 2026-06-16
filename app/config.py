"""Application configuration — all tunable constants live here."""
from __future__ import annotations

from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "project_control_center.db"
EXPORTS_DIR = DATA_DIR / "exports" / "mindmaps"
SAMPLE_PROJECTS_DIR = BASE_DIR / "sample_projects"

# ── App identity ─────────────────────────────────────────────────────────────
APP_TITLE = "Project Control Center"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = "Local read-only web dashboard for managing and inspecting projects."

# ── Scanner defaults ──────────────────────────────────────────────────────────
DEFAULT_IGNORED_FOLDERS: list[str] = [
    ".git", "node_modules", ".venv", "venv", "env", "__pycache__",
    "build", "dist", ".pio", ".gradle", ".idea", ".vscode",
    "target", "out", "coverage", "vendor", ".next", ".cache",
]

IMPORTANT_FILES: list[str] = [
    "README.md", "TODO.md", "ROADMAP.md", "CHANGELOG.md",
    "docker-compose.yml", "Dockerfile", "platformio.ini",
    "requirements.txt", "pyproject.toml", "package.json",
    "build.gradle", "settings.gradle", "AndroidManifest.xml",
    "main.cpp", "main.py", "app.py", "config.h", ".env.example",
]

# ── File viewer ───────────────────────────────────────────────────────────────
MAX_PREVIEW_BYTES: int = 1 * 1024 * 1024  # 1 MB

ALLOWED_TEXT_EXTENSIONS: set[str] = {
    ".md", ".txt", ".py", ".cpp", ".c", ".h", ".hpp", ".ino",
    ".js", ".ts", ".html", ".css", ".json", ".yaml", ".yml",
    ".toml", ".ini", ".sh", ".kt", ".java", ".xml", ".csv",
    ".rs", ".go", ".rb", ".php", ".swift", ".sql",
}

# ── Protected file patterns ───────────────────────────────────────────────────
PROTECTED_PATTERNS: list[str] = [
    ".env", ".env.*",
    "*.pem", "*.key", "*.p12", "*.pfx",
    "id_rsa", "id_ed25519",
    "credentials.json", "service-account.json",
    "secrets.*", "*secret*", "*password*", "*token*",
    "*.sqlite", "*.db",
]

# ── Task marker priorities ────────────────────────────────────────────────────
HIGH_PRIORITY_KEYWORDS: list[str] = ["HIGH", "P1", "CRITICAL"]
MEDIUM_PRIORITY_KEYWORDS: list[str] = ["MEDIUM", "P2"]
LOW_PRIORITY_KEYWORDS: list[str] = ["LOW", "P3"]

# ── Project types ─────────────────────────────────────────────────────────────
PROJECT_TYPES: list[str] = [
    "Embedded / ESP32",
    "Modbus / RS485",
    "Backend / FastAPI",
    "Android App",
    "WordPress / Website",
    "Hardware / PCB",
    "Camera / ONVIF",
    "Documentation",
    "UPSC / UP PCS Study Notes",
    "Business / Product Planning",
    "General",
]
