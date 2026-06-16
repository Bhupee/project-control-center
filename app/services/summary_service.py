"""Project summary generation using scanner, task, and git services."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import IGNORED_FOLDERS, IMPORTANT_FILES, RISK_MARKER_THRESHOLD
from app.services.file_utils import is_protected_file, read_text_preview
from app.services.git_service import get_git_status
from app.services.scanner_service import scan_project
from app.services.task_extraction import count_markers, extract_tasks_for_project


def _read_safe_text(file_path: Path, max_bytes: int = 8192) -> str | None:
    """Read bounded text from a safe, non-protected file."""
    if is_protected_file(file_path):
        return None
    try:
        stat = file_path.stat()
    except OSError:
        return None
    if stat.st_size > max_bytes:
        try:
            with file_path.open("rb") as handle:
                raw = handle.read(max_bytes)
            return raw.decode("utf-8", errors="ignore")
        except OSError:
            return None
    return read_text_preview(file_path)


def _is_under_ignored(path: Path) -> bool:
    return any(part in IGNORED_FOLDERS or part.startswith(".") for part in path.parts)


def _iter_safe_files(root: Path, pattern: str, *, limit: int = 10) -> list[Path]:
    found: list[Path] = []
    for match in root.rglob(pattern):
        if _is_under_ignored(match.relative_to(root)):
            continue
        if is_protected_file(match):
            continue
        found.append(match)
        if len(found) >= limit:
            break
    return found


def detect_technologies(root: Path) -> list[str]:
    """Detect technologies using safe file-based heuristics only."""
    if not root.exists() or not root.is_dir():
        return []

    techs: list[str] = []

    platformio = root / "platformio.ini"
    if platformio.exists():
        techs.append("PlatformIO")
        content = _read_safe_text(platformio)
        if content:
            lower = content.lower()
            if "esp32" in lower:
                techs.append("ESP32")
            if "arduino" in lower:
                techs.append("Arduino")
            if "mqtt" in lower:
                techs.append("MQTT")
            if "modbus" in lower:
                techs.append("Modbus")

    if any(
        (root / name).exists()
        for name in ("requirements.txt", "pyproject.toml", "setup.py", "Pipfile")
    ) or _iter_safe_files(root, "*.py", limit=1):
        techs.append("Python")

    for candidate in (root / "requirements.txt", root / "pyproject.toml"):
        if candidate.exists():
            content = _read_safe_text(candidate)
            if content and "fastapi" in content.lower():
                techs.append("FastAPI")
                break

    if not any(t == "FastAPI" for t in techs):
        for py_file in _iter_safe_files(root, "*.py", limit=25):
            content = _read_safe_text(py_file, max_bytes=5000)
            if content and ("from fastapi" in content.lower() or "import fastapi" in content.lower()):
                techs.append("FastAPI")
                break

    package_json = root / "package.json"
    if package_json.exists():
        techs.append("Node")
        content = _read_safe_text(package_json)
        if content and "react" in content.lower():
            techs.append("React")

    if (root / "Dockerfile").exists() or any(root.rglob("Dockerfile")):
        techs.append("Docker")

    if any(
        (root / name).exists()
        for name in ("docker-compose.yml", "docker-compose.yaml")
    ):
        techs.append("Docker Compose")

    if (root / "wp-content").is_dir():
        techs.append("WordPress")

    if _iter_safe_files(root, "AndroidManifest.xml", limit=1):
        techs.append("Android")

    for gradle in _iter_safe_files(root, "build.gradle", limit=5):
        content = _read_safe_text(gradle)
        if not content:
            continue
        lower = content.lower()
        if "android" in lower or "com.android" in lower:
            techs.append("Android")
        if "kotlin" in lower:
            techs.append("Kotlin")
        if "java" in lower:
            techs.append("Java")

    if _iter_safe_files(root, "*.kt", limit=1):
        techs.append("Kotlin")
    if _iter_safe_files(root, "*.java", limit=1):
        techs.append("Java")
    if _iter_safe_files(root, "*.ino", limit=1):
        techs.append("Arduino")

    for config_h in _iter_safe_files(root, "config.h", limit=5):
        content = _read_safe_text(config_h)
        if content and "esp32" in content.lower():
            techs.append("ESP32")
            break

    if _iter_safe_files(root, "*.kicad_pcb", limit=1) or _iter_safe_files(root, "*.kicad_pro", limit=1):
        techs.append("KiCad")

    for match in _iter_safe_files(root, "*mqtt*", limit=3):
        if "mqtt" in match.name.lower():
            techs.append("MQTT")
            break
    for match in _iter_safe_files(root, "*modbus*", limit=3):
        if "modbus" in match.name.lower():
            techs.append("Modbus")
            break

    for config in _iter_safe_files(root, "*.yaml", limit=10) + _iter_safe_files(root, "*.yml", limit=10):
        content = _read_safe_text(config, max_bytes=4096)
        if not content:
            continue
        lower = content.lower()
        if "mqtt" in lower and "MQTT" not in techs:
            techs.append("MQTT")
        if "modbus" in lower and "Modbus" not in techs:
            techs.append("Modbus")

    return list(dict.fromkeys(techs))


def detect_important_files(scan: dict[str, Any], root: Path) -> list[dict[str, Any]]:
    """Return important files found during scan (metadata only)."""
    if not scan.get("path_exists"):
        return []
    return [
        {
            "name": item["name"],
            "relative_path": item["relative_path"],
            "size": item["size"],
            "modified_at": item["modified_at"],
        }
        for item in scan.get("important_files", [])
    ]


def _has_tests(root: Path, scan: dict[str, Any]) -> bool:
    if (root / "tests").is_dir() or (root / "test").is_dir():
        return True
    if any(root.rglob("pytest.ini")) or any(root.rglob("jest.config.*")):
        return True
    for item in scan.get("all_files", []):
        rel = item["relative_path"].lower()
        name = item["name"].lower()
        if "/tests/" in f"/{rel}/" or rel.startswith("tests/"):
            return True
        if name.startswith("test_") and name.endswith(".py"):
            return True
        if name.endswith("_test.go") or name.endswith(".spec.ts") or name.endswith(".spec.js"):
            return True
    return False


def _has_setup_instructions(root: Path) -> bool:
    readme = root / "README.md"
    if readme.exists() and not is_protected_file(readme):
        content = _read_safe_text(readme, max_bytes=16384)
        if content:
            lower = content.lower()
            for phrase in (
                "pip install",
                "npm install",
                "yarn install",
                "poetry install",
                "make install",
                "python -m venv",
                "platformio run",
            ):
                if phrase in lower:
                    return True
    return any(
        (root / name).exists()
        for name in ("requirements.txt", "package.json", "pyproject.toml", "Makefile", "platformio.ini")
    )


def detect_risk_indicators(
    *,
    root: Path,
    scan: dict[str, Any],
    marker_counts: dict[str, int],
    git: dict[str, Any],
) -> list[str]:
    """Return human-readable risk indicators for a project."""
    risks: list[str] = []
    if not scan.get("path_exists"):
        return risks

    has_readme = (root / "README.md").exists() or any(
        item["name"].lower() == "readme.md" for item in scan.get("important_files", [])
    )
    if not has_readme:
        risks.append("No README found")

    if not _has_tests(root, scan):
        risks.append("No tests detected")

    marker_total = (
        marker_counts.get("TODO", 0)
        + marker_counts.get("FIXME", 0)
        + marker_counts.get("BUG", 0)
    )
    if marker_total >= RISK_MARKER_THRESHOLD:
        risks.append(f"Many TODO/FIXME/BUG markers ({marker_total})")

    if git.get("is_git_repo") and not git.get("is_clean"):
        risks.append("Dirty Git working tree")

    if scan.get("protected_files"):
        risks.append("Protected/sensitive files present")

    if scan.get("large_files"):
        risks.append("Large files present (>5 MB)")

    if not _has_setup_instructions(root):
        risks.append("Missing setup instructions")

    env_exists = (root / ".env").exists()
    env_example_exists = (root / ".env.example").exists()
    if env_exists and not env_example_exists:
        risks.append("Missing .env.example where .env exists")

    return risks


def generate_summary_for_project(project: dict[str, Any]) -> dict[str, Any]:
    """Build a read-only project summary from existing services."""
    project_name = project.get("name", "Unknown")
    project_type = project.get("project_type") or project.get("language", "Unknown")
    path_str = project.get("path", "")
    root = Path(path_str) if path_str else Path(".")

    scan = scan_project(root)
    git = get_git_status(root)
    tasks = extract_tasks_for_project(project)
    marker_counts = count_markers(tasks)

    technologies = detect_technologies(root) if scan["path_exists"] else []
    important_files = detect_important_files(scan, root)
    risk_indicators = detect_risk_indicators(
        root=root,
        scan=scan,
        marker_counts=marker_counts,
        git=git,
    )

    recent_files = [
        {
            "relative_path": item["relative_path"],
            "size": item["size"],
            "modified_at": item["modified_at"],
        }
        for item in scan.get("recent_files", [])
        if not item.get("protected")
    ]

    protected_files = scan.get("protected_files", [])

    return {
        "project_name": project_name,
        "project_type": project_type,
        "path": path_str,
        "path_exists": scan["path_exists"],
        "path_status": scan["path_status"],
        "git": git,
        "technologies": technologies,
        "file_count": scan["file_count"],
        "folder_count": scan["folder_count"],
        "important_file_count": len(important_files),
        "protected_file_count": len(protected_files),
        "important_files": important_files,
        "protected_files": protected_files,
        "marker_counts": marker_counts,
        "todo_count": marker_counts.get("TODO", 0),
        "fixme_count": marker_counts.get("FIXME", 0),
        "bug_count": marker_counts.get("BUG", 0),
        "hack_count": marker_counts.get("HACK", 0),
        "recent_files": recent_files,
        "risk_indicators": risk_indicators,
    }
