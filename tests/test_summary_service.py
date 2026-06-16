"""Tests for Phase 6 project summary service."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from app.services.scanner_service import scan_project
from app.services.summary_service import (
    detect_important_files,
    detect_risk_indicators,
    detect_technologies,
    generate_summary_for_project,
)


@pytest.fixture
def summary_project(tmp_path) -> dict:
    (tmp_path / "README.md").write_text("# Demo\npip install -r requirements.txt\n")
    (tmp_path / "requirements.txt").write_text("fastapi\nuvicorn\n")
    (tmp_path / "pyproject.toml").write_text("[project]\nname = 'demo'\n")
    (tmp_path / "platformio.ini").write_text("[env:esp32dev]\nplatform = espressif32\n")
    (tmp_path / "Dockerfile").write_text("FROM python:3.12\n")
    (tmp_path / "docker-compose.yml").write_text("services:\n  app:\n    build: .\n")
    (tmp_path / "package.json").write_text('{"dependencies": {"react": "18.0.0"}}\n')
    (tmp_path / "config.yaml").write_text("mqtt:\n  broker: localhost\n")

    src = tmp_path / "src"
    src.mkdir()
    (src / "main.py").write_text("from fastapi import FastAPI\n# TODO: one\n")
    (src / "app.kt").write_text("fun main() {}\n")
    (src / "Device.java").write_text("class Device {}\n")

    tests = tmp_path / "tests"
    tests.mkdir()
    (tests / "test_main.py").write_text("def test_ok():\n    assert True\n")

    (tmp_path / "project.kicad_pcb").write_text("(kicad_pcb)\n")

    protected = tmp_path / ".env"
    protected.write_text("password=secret\n")

    return {
        "id": "summary-fixture",
        "name": "Summary Demo",
        "path": str(tmp_path),
        "project_type": "Python",
    }


def test_technology_detection(summary_project):
    root = Path(summary_project["path"])
    techs = detect_technologies(root)
    expected = {
        "FastAPI",
        "Python",
        "PlatformIO",
        "ESP32",
        "Docker",
        "Docker Compose",
        "Node",
        "React",
        "Kotlin",
        "Java",
        "MQTT",
        "KiCad",
    }
    assert expected.issubset(set(techs))


def test_important_file_detection(summary_project):
    scan = scan_project(Path(summary_project["path"]))
    important = detect_important_files(scan, Path(summary_project["path"]))
    names = {item["name"] for item in important}
    assert "README.md" in names
    assert "requirements.txt" in names
    assert "pyproject.toml" in names
    assert "platformio.ini" in names
    assert "Dockerfile" in names
    assert "docker-compose.yml" in names
    assert "package.json" in names
    assert "config.yaml" in names


def test_risk_detection_missing_readme(tmp_path):
    (tmp_path / "main.py").write_text("# TODO: a\n# FIXME: b\n# BUG: c\n# TODO: d\n# FIXME: e\n")
    (tmp_path / ".env").write_text("SECRET=1\n")
    scan = scan_project(tmp_path)
    marker_counts = {"TODO": 2, "FIXME": 2, "BUG": 1, "HACK": 0}
    git = {"is_git_repo": True, "is_clean": False}
    risks = detect_risk_indicators(root=tmp_path, scan=scan, marker_counts=marker_counts, git=git)
    assert "No README found" in risks
    assert "No tests detected" in risks
    assert any("TODO/FIXME/BUG" in risk for risk in risks)
    assert "Dirty Git working tree" in risks
    assert "Protected/sensitive files present" in risks
    assert "Missing .env.example where .env exists" in risks


def test_missing_project_path_handled():
    project = {
        "id": "missing",
        "name": "Missing",
        "path": "/nonexistent/project/path",
        "project_type": "Python",
    }
    summary = generate_summary_for_project(project)
    assert summary["path_exists"] is False
    assert summary["path_status"] == "missing"
    assert summary["file_count"] == 0
    assert summary["technologies"] == []


def test_empty_project(tmp_path):
    project = {
        "id": "empty",
        "name": "Empty",
        "path": str(tmp_path),
        "project_type": "General",
    }
    summary = generate_summary_for_project(project)
    assert summary["path_exists"] is True
    assert summary["file_count"] == 0
    assert summary["folder_count"] == 0
    assert summary["todo_count"] == 0


def test_protected_file_handling(summary_project):
    summary = generate_summary_for_project(summary_project)
    assert summary["protected_file_count"] >= 1
    assert any(item["name"] == ".env" for item in summary["protected_files"])
    assert all("relative_path" in item for item in summary["protected_files"])
    body = str(summary["protected_files"])
    assert "secret" not in body


def test_summary_generation(summary_project):
    summary = generate_summary_for_project(summary_project)
    assert summary["project_name"] == "Summary Demo"
    assert summary["project_type"] == "Python"
    assert summary["path_exists"] is True
    assert summary["path_status"] == "accessible"
    assert summary["file_count"] > 0
    assert summary["important_file_count"] > 0
    assert summary["todo_count"] >= 1
    assert summary["recent_files"]
    assert summary["technologies"]


def test_summary_with_mock_git(summary_project):
    git = {
        "is_git_repo": True,
        "branch": "main",
        "is_clean": True,
        "modified_count": 0,
        "untracked_count": 0,
        "error": "",
    }
    with patch("app.services.summary_service.get_git_status", return_value=git):
        summary = generate_summary_for_project(summary_project)
    assert summary["git"]["branch"] == "main"
    assert summary["git"]["is_clean"] is True


def test_large_file_risk(tmp_path):
    large = tmp_path / "big.bin"
    large.write_bytes(b"x" * (5 * 1024 * 1024 + 1))
    scan = scan_project(tmp_path)
    risks = detect_risk_indicators(
        root=tmp_path,
        scan=scan,
        marker_counts={"TODO": 0, "FIXME": 0, "BUG": 0},
        git={"is_git_repo": False},
    )
    assert "Large files present (>5 MB)" in risks
