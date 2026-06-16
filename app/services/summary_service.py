"""Project summary and technology detection service."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.services.scanner_service import scan_project
from app.services.git_service import get_git_status
from app.services.task_service import scan_project_tasks


def _detect_technologies(root: Path) -> list[str]:
    techs: list[str] = []
    checks = [
        ("platformio.ini", "PlatformIO / Embedded"),
        ("src/main.cpp", "C++ firmware"),
        ("include/config.h", "ESP32-style firmware config"),
        ("requirements.txt", "Python"),
        ("pyproject.toml", "Python"),
        ("package.json", "Node/JS project"),
        ("build.gradle", "Android/Gradle"),
        ("AndroidManifest.xml", "Android"),
        ("docker-compose.yml", "Docker Compose"),
        ("Dockerfile", "Docker"),
        ("wp-content", "WordPress"),
    ]
    for rel, label in checks:
        if (root / rel).exists():
            techs.append(label)

    for py_file in root.rglob("*.py"):
        if any(p in py_file.parts for p in (".venv", "venv", "node_modules", "__pycache__")):
            continue
        try:
            content = py_file.read_text(encoding="utf-8", errors="ignore")[:5000]
            if "fastapi" in content.lower() or "from fastapi" in content.lower():
                techs.append("FastAPI")
                break
        except OSError:
            continue

    for pcb in root.rglob("*.kicad_pcb"):
        techs.append("KiCad PCB")
        break

    if (root / "README.md").exists():
        techs.append("Documented project")

    return list(dict.fromkeys(techs))


def _estimate_loc(root: Path, ignored_folders: list[str], allowed_extensions: list[str]) -> int:
    ignored = set(ignored_folders)
    loc = 0

    def walk(p: Path) -> None:
        nonlocal loc
        try:
            for entry in p.iterdir():
                if entry.name in ignored:
                    continue
                if entry.is_dir():
                    walk(entry)
                elif entry.suffix.lower() in allowed_extensions:
                    try:
                        loc += sum(1 for _ in entry.open(encoding="utf-8", errors="ignore"))
                    except OSError:
                        pass
        except OSError:
            pass

    if root.exists():
        walk(root)
    return loc


def _detect_commands(root: Path) -> dict[str, str | None]:
    setup = test_cmd = None
    readme = root / "README.md"
    if readme.exists():
        try:
            text = readme.read_text(encoding="utf-8", errors="ignore").lower()
            for line in text.splitlines():
                if "pip install" in line or "npm install" in line or "make install" in line:
                    setup = line.strip()[:120]
                if "pytest" in line or "npm test" in line or "make test" in line:
                    test_cmd = line.strip()[:120]
        except OSError:
            pass

    if (root / "requirements.txt").exists() and not setup:
        setup = "pip install -r requirements.txt"
    if (root / "pyproject.toml").exists() and not test_cmd:
        test_cmd = "pytest"
    return {"setup": setup, "test": test_cmd}


def _risk_indicators(
    scan: dict[str, Any],
    tasks: list[dict[str, Any]],
    git: dict[str, Any],
    root: Path,
) -> list[str]:
    risks = []
    important_names = {f["name"] for f in scan.get("important_files", [])}
    if "README.md" not in important_names and not (root / "README.md").exists():
        risks.append("No README found")
    if not any("test" in f.get("relative_path", "").lower() for f in scan.get("important_files", [])):
        tests_dir = root / "tests"
        if not tests_dir.exists():
            risks.append("No tests folder detected")

    bug_fixme = sum(1 for t in tasks if t["marker"] in ("BUG", "FIXME"))
    if bug_fixme >= 5:
        risks.append(f"Many TODO/FIXME/BUG markers ({bug_fixme})")

    if git.get("is_git_repo") and not git.get("is_clean"):
        risks.append("Dirty Git working tree")

    if scan.get("protected_files"):
        risks.append("Protected/sensitive files present")

    large = [f for f in scan.get("recent_files", []) if f.get("size", 0) > 5_000_000]
    if large:
        risks.append("Large files present (>5 MB)")

    if not _detect_commands(root).get("setup"):
        risks.append("Missing setup instructions")

    env_exists = (root / ".env").exists()
    env_example = (root / ".env.example").exists()
    if env_exists and not env_example:
        risks.append("Missing .env.example where .env exists")

    return risks


def generate_summary(
    project_path: str,
    project_name: str,
    project_type: str,
    ignored_folders: list[str],
    allowed_extensions: list[str],
    protected_patterns: list[str] | None = None,
    project_id: int = 0,
) -> dict[str, Any]:
    root = Path(project_path)
    scan = scan_project(project_path, ignored_folders, protected_patterns)
    tasks = scan_project_tasks(
        project_path, project_id, project_name, ignored_folders, allowed_extensions, protected_patterns
    )
    git = get_git_status(project_path)
    technologies = _detect_technologies(root) if scan["path_exists"] else []
    loc = _estimate_loc(root, ignored_folders, allowed_extensions) if scan["path_exists"] else 0
    commands = _detect_commands(root) if scan["path_exists"] else {"setup": None, "test": None}

    todo_count = sum(1 for t in tasks if t["marker"] == "TODO")
    fixme_count = sum(1 for t in tasks if t["marker"] == "FIXME")
    bug_count = sum(1 for t in tasks if t["marker"] == "BUG")

    readme_summary = None
    readme_path = root / "README.md"
    if readme_path.exists():
        try:
            text = readme_path.read_text(encoding="utf-8", errors="ignore")
            readme_summary = text[:500].strip()
            if len(text) > 500:
                readme_summary += "..."
        except OSError:
            pass

    deployment_files = [
        f for f in scan.get("important_files", [])
        if f["name"] in ("Dockerfile", "docker-compose.yml")
    ]

    risks = _risk_indicators(scan, tasks, git, root)

    return {
        "project_name": project_name,
        "project_type": project_type,
        "path": project_path,
        "path_exists": scan["path_exists"],
        "technologies": technologies,
        "file_count": scan["file_count"],
        "folder_count": scan["folder_count"],
        "loc_estimate": loc,
        "readme_summary": readme_summary,
        "important_files": scan.get("important_files", []),
        "setup_command": commands.get("setup"),
        "test_command": commands.get("test"),
        "deployment_files": deployment_files,
        "todo_count": todo_count,
        "fixme_count": fixme_count,
        "bug_count": bug_count,
        "total_tasks": len(tasks),
        "risk_indicators": risks,
        "recent_files": scan.get("recent_files", []),
        "git": git,
        "protected_files_count": len(scan.get("protected_files", [])),
    }
