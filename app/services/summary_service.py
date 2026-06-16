"""Project summary service — technology detection, risk indicators, stats."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import DEFAULT_IGNORED_FOLDERS
from app.security import is_protected_file
from app.services.scanner_service import scan_directory
from app.services.task_service import extract_tasks


def _read_safe(path: Path, max_bytes: int = 4096) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")[:max_bytes]
    except (OSError, PermissionError):
        return ""


def detect_technologies(project_path: Path) -> list[str]:
    """Return list of detected technology labels."""
    techs: list[str] = []

    checks = [
        ("platformio.ini", "PlatformIO / Embedded"),
        ("src/main.cpp", "C++ Firmware"),
        ("main.cpp", "C++ Firmware"),
        ("include/config.h", "ESP32-style Config"),
        ("requirements.txt", "Python"),
        ("pyproject.toml", "Python"),
        ("package.json", "Node.js / JavaScript"),
        ("build.gradle", "Android / Gradle"),
        ("AndroidManifest.xml", "Android"),
        ("docker-compose.yml", "Docker Compose"),
        ("Dockerfile", "Docker"),
        (".kicad_pcb", "KiCad PCB"),
    ]

    for filename, label in checks:
        if (project_path / filename).exists():
            techs.append(label)

    # FastAPI detection via file content
    main_files = ["main.py", "app.py", "app/main.py"]
    for mf in main_files:
        fp = project_path / mf
        if fp.exists():
            content = _read_safe(fp)
            if "fastapi" in content.lower():
                techs.append("FastAPI")
                break

    # WordPress detection
    if (project_path / "wp-content").exists():
        techs.append("WordPress")

    # README existence
    if (project_path / "README.md").exists():
        techs.append("Documented")

    return list(dict.fromkeys(techs))  # deduplicate, preserve order


def _estimate_loc(project_path: Path, ignored_set: set[str]) -> int:
    """Rough lines-of-code estimate."""
    total = 0
    code_exts = {".py", ".js", ".ts", ".cpp", ".c", ".h", ".java", ".kt", ".go", ".rs"}

    def walk(d: Path) -> None:
        nonlocal total
        try:
            for entry in d.iterdir():
                if entry.is_symlink():
                    continue
                if entry.is_dir():
                    if entry.name in ignored_set:
                        continue
                    walk(entry)
                elif entry.suffix.lower() in code_exts:
                    try:
                        if entry.stat().st_size < 500_000:
                            lines = entry.read_text(encoding="utf-8", errors="replace").count("\n")
                            total += lines
                    except (OSError, PermissionError):
                        pass
        except (PermissionError, OSError):
            pass

    walk(project_path)
    return total


def build_summary(
    project_id: int,
    project_name: str,
    project_path: Path,
    project_type: str,
    ignored_folders: list[str] | None = None,
) -> dict[str, Any]:
    """Build a complete project summary dict."""
    if ignored_folders is None:
        ignored_folders = DEFAULT_IGNORED_FOLDERS
    ignored_set = set(ignored_folders)

    scan = scan_directory(project_path, ignored_folders)
    tasks = extract_tasks(project_id, project_name, project_path, ignored_folders)

    todo_count = sum(1 for t in tasks if t["marker"] == "TODO")
    fixme_count = sum(1 for t in tasks if t["marker"] == "FIXME")
    bug_count = sum(1 for t in tasks if t["marker"] == "BUG")
    hack_count = sum(1 for t in tasks if t["marker"] == "HACK")

    techs = detect_technologies(project_path) if scan["exists"] else []
    loc = _estimate_loc(project_path, ignored_set) if scan["exists"] else 0

    # README summary
    readme_text = ""
    readme_path = project_path / "README.md"
    if readme_path.exists():
        raw = _read_safe(readme_path, max_bytes=2000)
        lines = [l for l in raw.splitlines() if l.strip() and not l.startswith("#")]
        readme_text = " ".join(lines[:5]).strip()[:500]

    # Detect setup / test / deploy signals
    setup_commands: list[str] = []
    test_commands: list[str] = []
    deploy_files: list[str] = []

    req = project_path / "requirements.txt"
    pyproject = project_path / "pyproject.toml"
    pkgjson = project_path / "package.json"
    makefile = project_path / "Makefile"
    dockerfile = project_path / "Dockerfile"
    dc = project_path / "docker-compose.yml"
    platformio = project_path / "platformio.ini"

    if req.exists():
        setup_commands.append("pip install -r requirements.txt")
    if pyproject.exists():
        setup_commands.append("pip install -e .")
    if pkgjson.exists():
        setup_commands.append("npm install")
    if makefile.exists():
        content = _read_safe(makefile)
        if "install" in content:
            setup_commands.append("make install")
        if "test" in content:
            test_commands.append("make test")
    if (project_path / "tests").exists() or (project_path / "test").exists():
        test_commands.append("pytest")
    if (project_path / "package.json").exists():
        test_commands.append("npm test")
    if dockerfile.exists():
        deploy_files.append("Dockerfile")
    if dc.exists():
        deploy_files.append("docker-compose.yml")
    if platformio.exists():
        deploy_files.append("platformio.ini")

    # Risk indicators
    risks: list[str] = []
    if not (project_path / "README.md").exists():
        risks.append("No README.md")
    if not (project_path / "tests").exists() and not (project_path / "test").exists():
        risks.append("No tests folder")
    if todo_count + fixme_count + bug_count > 10:
        risks.append(f"High TODO/FIXME/BUG count ({todo_count + fixme_count + bug_count})")
    if scan.get("protected_files"):
        risks.append("Protected files present")
    if not setup_commands:
        risks.append("No setup instructions detected")
    env_example = project_path / ".env.example"
    env_file = project_path / ".env"
    if env_file.exists() and not env_example.exists():
        risks.append("Has .env but missing .env.example")

    return {
        "exists": scan["exists"],
        "file_count": scan["file_count"],
        "folder_count": scan["folder_count"],
        "loc_estimate": loc,
        "technologies": techs,
        "readme_summary": readme_text,
        "important_files": scan["important_files"],
        "recent_files": scan["recent_files"],
        "setup_commands": setup_commands,
        "test_commands": test_commands,
        "deploy_files": deploy_files,
        "todo_count": todo_count,
        "fixme_count": fixme_count,
        "bug_count": bug_count,
        "hack_count": hack_count,
        "task_total": len(tasks),
        "risk_indicators": risks,
        "protected_files": scan.get("protected_files", []),
    }
