"""Application configuration for file scanning and task extraction."""

from pathlib import Path

# Folders skipped during filesystem walks
IGNORED_FOLDERS = frozenset({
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
    ".tox",
    ".mypy_cache",
    ".pytest_cache",
    ".eggs",
})

# Basenames that must never be scanned (secrets, locks, registry)
PROTECTED_FILES = frozenset({
    ".env",
    ".env.local",
    ".env.production",
    "registry.json",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
    "id_rsa",
    "id_ed25519",
    "credentials.json",
    "service-account.json",
    "secrets.json",
    "secrets.yaml",
})

# fnmatch patterns for protected files (Phase 7 tree viewer)
PROTECTED_PATTERNS = (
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
)

# Extensions considered safe for text preview / task scanning
SAFE_TEXT_EXTENSIONS = frozenset({
    ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs",
    ".py", ".pyw", ".pyi",
    ".go", ".java", ".rb", ".rs", ".c", ".cpp", ".h", ".hpp", ".cs",
    ".php", ".swift", ".kt", ".kts", ".scala", ".clj", ".ex", ".exs",
    ".sh", ".bash", ".zsh", ".fish",
    ".html", ".htm", ".css", ".scss", ".sass", ".less",
    ".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".md", ".markdown", ".txt", ".rst", ".adoc",
    ".sql", ".graphql", ".vue", ".svelte",
    ".dockerfile",
})

# Maximum file size (bytes) to read for task extraction
MAX_FILE_PREVIEW_BYTES = 512 * 1024

# Extensions allowed in the read-only file viewer (Phase 8)
PREVIEW_EXTENSIONS = frozenset({
    ".md", ".txt", ".py", ".cpp", ".c", ".h", ".hpp", ".ino",
    ".js", ".ts", ".html", ".css", ".json", ".yaml", ".yml",
    ".toml", ".ini", ".sh", ".kt", ".java", ".xml", ".csv",
})

# Maximum file size (bytes) for the secure file viewer preview
MAX_FILE_VIEWER_BYTES = 1024 * 1024

# Supported task markers (order matters for regex alternation)
TASK_MARKERS = ("TODO", "FIXME", "BUG", "HACK", "NOTE", "REVIEW", "WARNING")

# Registry file location (repo root) — legacy one-time import only
REGISTRY_FILE = Path(__file__).resolve().parent.parent / "registry.json"

# SQLite database
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DB_PATH = DATA_DIR / "project_control_center.db"

# Mindmap export directory (never inside registered project folders)
MINDMAP_EXPORT_DIR = DATA_DIR / "exports" / "mindmaps"

# Demo fixtures seeded when DB and registry.json are both empty

# Basenames flagged as important project files during scans
IMPORTANT_FILES = frozenset({
    "README.md",
    "readme.md",
    "requirements.txt",
    "pyproject.toml",
    "platformio.ini",
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "AndroidManifest.xml",
    "package.json",
    "build.gradle",
    "settings.gradle",
    "setup.py",
    "Makefile",
    "config.yaml",
    "config.yml",
    "config.ini",
    "config.json",
    "config.toml",
    "config.cfg",
    "config.conf",
    ".env.example",
})

# File size threshold (bytes) for large-file risk indicators
LARGE_FILE_THRESHOLD_BYTES = 5 * 1024 * 1024

# Combined task markers that trigger the "many markers" risk warning
RISK_MARKER_THRESHOLD = 5

# Demo projects seeded when SQLite and registry.json are both empty
SAMPLE_PROJECTS: list[dict] = [
    {
        "id": "todo-app",
        "name": "TodoApp (React)",
        "path": "/home/xx/projects/todo-app",
        "language": "JavaScript",
        "project_type": "JavaScript",
        "description": "A full-stack React + Node todo application with authentication.",
        "tags": ["react", "node", "mongodb"],
        "registered": "2026-05-10",
    },
    {
        "id": "api-service",
        "name": "API Service (Node)",
        "path": "/home/xx/projects/api-service",
        "language": "TypeScript",
        "project_type": "TypeScript",
        "description": "REST API microservice with JWT auth, rate limiting, and OpenAPI docs.",
        "tags": ["typescript", "express", "postgres"],
        "registered": "2026-04-22",
    },
    {
        "id": "data-pipeline",
        "name": "Data Pipeline (Python)",
        "path": "/home/xx/projects/data-pipeline",
        "language": "Python",
        "project_type": "Python",
        "description": "ETL pipeline for ingesting, transforming and loading sensor data.",
        "tags": ["python", "pandas", "airflow"],
        "registered": "2026-03-15",
    },
]
