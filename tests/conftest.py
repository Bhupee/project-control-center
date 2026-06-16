"""Shared pytest fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
SAMPLE_PROJECT = FIXTURES_DIR / "sample_project"


@pytest.fixture
def sample_project_path() -> Path:
    return SAMPLE_PROJECT


@pytest.fixture
def sample_project() -> dict:
    return {
        "id": "sample",
        "name": "Sample Project",
        "path": str(SAMPLE_PROJECT),
        "language": "Python",
        "project_type": "Python",
    }
