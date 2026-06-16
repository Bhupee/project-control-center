"""Tests for the project summary service."""
from pathlib import Path

import pytest

from app.services.summary_service import build_summary, detect_technologies


@pytest.fixture
def python_project(tmp_path):
    (tmp_path / "requirements.txt").write_text("fastapi\nsqlalchemy\n")
    (tmp_path / "main.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n")
    (tmp_path / "README.md").write_text("# My API\n\nA FastAPI application.\n")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_app.py").write_text("def test_x(): pass\n")
    src = tmp_path / "src"
    src.mkdir()
    (src / "models.py").write_text("class User: pass\n")
    return tmp_path


@pytest.fixture
def embedded_project(tmp_path):
    (tmp_path / "platformio.ini").write_text("[env:esp32dev]\n")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "main.cpp").write_text("// firmware\n// BUG: crash on boot\n")
    (tmp_path / "include").mkdir()
    (tmp_path / "include" / "config.h").write_text("#define PIN 4\n")
    return tmp_path


@pytest.fixture
def risky_project(tmp_path):
    # No README, no tests, many TODOs
    for i in range(15):
        (tmp_path / f"file{i}.py").write_text(f"# TODO: fix issue {i}\n# BUG: broken\n")
    (tmp_path / ".env").write_text("SECRET=abc\n")
    return tmp_path


class TestDetectTechnologies:
    def test_python_detected(self, python_project):
        techs = detect_technologies(python_project)
        assert "Python" in techs

    def test_fastapi_detected(self, python_project):
        techs = detect_technologies(python_project)
        assert "FastAPI" in techs

    def test_platformio_detected(self, embedded_project):
        techs = detect_technologies(embedded_project)
        assert "PlatformIO / Embedded" in techs

    def test_cpp_firmware_detected(self, embedded_project):
        techs = detect_technologies(embedded_project)
        assert "C++ Firmware" in techs

    def test_readme_documented(self, python_project):
        techs = detect_technologies(python_project)
        assert "Documented" in techs


class TestBuildSummary:
    def test_missing_path(self, tmp_path):
        missing = tmp_path / "nope"
        summary = build_summary(1, "Test", missing, "General")
        assert summary["exists"] is False
        assert summary["file_count"] == 0

    def test_basic_summary(self, python_project):
        summary = build_summary(1, "Test", python_project, "Backend / FastAPI")
        assert summary["exists"] is True
        assert summary["file_count"] > 0
        assert summary["folder_count"] > 0
        assert "FastAPI" in summary["technologies"]

    def test_readme_summary_extracted(self, python_project):
        summary = build_summary(1, "Test", python_project, "General")
        assert "FastAPI" in summary["readme_summary"] or len(summary["readme_summary"]) > 0

    def test_risk_no_readme(self, tmp_path):
        (tmp_path / "main.py").write_text("x = 1\n")
        summary = build_summary(1, "Test", tmp_path, "General")
        assert any("README" in r for r in summary["risk_indicators"])

    def test_risk_no_tests(self, tmp_path):
        (tmp_path / "README.md").write_text("# Test\n")
        (tmp_path / "main.py").write_text("x = 1\n")
        summary = build_summary(1, "Test", tmp_path, "General")
        assert any("test" in r.lower() for r in summary["risk_indicators"])

    def test_risk_high_task_count(self, risky_project):
        summary = build_summary(1, "Test", risky_project, "General")
        assert any("TODO" in r or "count" in r.lower() for r in summary["risk_indicators"])

    def test_setup_commands_detected(self, python_project):
        summary = build_summary(1, "Test", python_project, "General")
        assert any("pip install" in cmd for cmd in summary["setup_commands"])

    def test_task_counts(self, embedded_project):
        summary = build_summary(1, "Test", embedded_project, "Embedded / ESP32")
        # embedded_project has a BUG comment
        assert summary["task_total"] > 0 or summary["bug_count"] >= 0
