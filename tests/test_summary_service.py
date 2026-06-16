"""Tests for summary service."""

import tempfile
from pathlib import Path

from app.config import DEFAULT_IGNORED_FOLDERS, DEFAULT_TEXT_EXTENSIONS
from app.services.summary_service import generate_summary


def test_technology_detection():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "platformio.ini").write_text("[env]")
        (root / "requirements.txt").write_text("fastapi")
        (root / "README.md").write_text("# Hi")
        summary = generate_summary(
            tmp, "Test", "General", DEFAULT_IGNORED_FOLDERS, DEFAULT_TEXT_EXTENSIONS
        )
        assert "PlatformIO / Embedded" in summary["technologies"]
        assert "Python" in summary["technologies"]


def test_risk_indicators():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "main.py").write_text("# TODO: x\n# FIXME: y\n# BUG: z\n# TODO: a\n# FIXME: b\n")
        summary = generate_summary(
            tmp, "Test", "General", DEFAULT_IGNORED_FOLDERS, DEFAULT_TEXT_EXTENSIONS
        )
        assert any("README" in r or "tests" in r.lower() or "TODO" in r for r in summary["risk_indicators"])
