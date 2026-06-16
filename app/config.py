"""Application configuration and defaults."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "project_control_center.db"
EXPORTS_DIR = DATA_DIR / "exports" / "mindmaps"
SAMPLE_PROJECTS_DIR = BASE_DIR / "sample_projects"

DEFAULT_IGNORED_FOLDERS = [
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "build",
    "dist",
    ".pio",
    ".gradle",
    ".idea",
    ".vscode",
    "target",
    "out",
    "coverage",
    "vendor",
    ".next",
    ".cache",
]

DEFAULT_PROTECTED_PATTERNS = [
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "id_rsa",
    "id_ed25519",
    "credentials.json",
    "service-account.json",
    "secrets.*",
    "*secret*",
    "*password*",
    "*token*",
    "*.sqlite",
    "*.db",
]

DEFAULT_IMPORTANT_FILES = [
    "README.md",
    "TODO.md",
    "ROADMAP.md",
    "CHANGELOG.md",
    "docker-compose.yml",
    "Dockerfile",
    "platformio.ini",
    "requirements.txt",
    "pyproject.toml",
    "package.json",
    "build.gradle",
    "settings.gradle",
    "AndroidManifest.xml",
    "main.cpp",
    "main.py",
    "app.py",
    "config.h",
    ".env.example",
]

DEFAULT_TEXT_EXTENSIONS = [
    ".md",
    ".txt",
    ".py",
    ".cpp",
    ".c",
    ".h",
    ".hpp",
    ".ino",
    ".js",
    ".ts",
    ".html",
    ".css",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".sh",
    ".kt",
    ".java",
    ".xml",
    ".csv",
]

PROJECT_TYPES = [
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

TASK_MARKERS = ["TODO", "FIXME", "BUG", "HACK", "NOTE", "REVIEW", "WARNING"]

DEFAULT_MAX_PREVIEW_SIZE = 1_048_576  # 1 MB
DEFAULT_APP_TITLE = "Project Control Center"

SAMPLE_PROJECT_SEEDS = [
    {
        "name": "ESP32 Modbus Controller",
        "path": str(SAMPLE_PROJECTS_DIR / "esp32_modbus_controller"),
        "project_type": "Embedded / ESP32",
        "description": "Sample ESP32 firmware with Modbus RTU communication.",
        "tags": "esp32,modbus,embedded",
    },
    {
        "name": "FastAPI Backend",
        "path": str(SAMPLE_PROJECTS_DIR / "fastapi_backend"),
        "project_type": "Backend / FastAPI",
        "description": "Sample FastAPI REST API with authentication stubs.",
        "tags": "python,fastapi,api",
    },
    {
        "name": "Android App Sample",
        "path": str(SAMPLE_PROJECTS_DIR / "android_app_sample"),
        "project_type": "Android App",
        "description": "Sample Android application structure.",
        "tags": "android,kotlin,mobile",
    },
    {
        "name": "WordPress Site Sample",
        "path": str(SAMPLE_PROJECTS_DIR / "wordpress_site_sample"),
        "project_type": "WordPress / Website",
        "description": "Sample WordPress theme and plugin structure.",
        "tags": "wordpress,php,website",
    },
    {
        "name": "Study Notes Sample",
        "path": str(SAMPLE_PROJECTS_DIR / "study_notes_sample"),
        "project_type": "UPSC / UP PCS Study Notes",
        "description": "Sample study notes and revision materials.",
        "tags": "study,notes,upsc",
    },
]
