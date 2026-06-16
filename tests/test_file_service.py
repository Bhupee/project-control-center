"""Tests for file service."""

import tempfile
from pathlib import Path

from app.services.file_service import read_file_preview


def test_safe_text_preview():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "hello.py"
        f.write_text("print('hello')\n")
        result = read_file_preview(tmp, "hello.py", [".py"], 1_048_576)
        assert result["found"]
        assert "hello" in result["content"]


def test_protected_file_hidden():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / ".env"
        f.write_text("SECRET=abc123")
        result = read_file_preview(tmp, ".env", [".env"], 1_048_576)
        assert result["protected"]
        assert result["content"] is None
        assert "Protected" in result["warning"]


def test_binary_file_not_previewed():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "data.bin"
        f.write_bytes(b"\x00\x01\x02\x03\xff\xfe")
        result = read_file_preview(tmp, "data.bin", [".bin"], 1_048_576)
        assert result["binary"] or result["error"]


def test_large_file_blocked():
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / "big.txt"
        f.write_text("x" * 2000)
        result = read_file_preview(tmp, "big.txt", [".txt"], 500)
        assert result["too_large"]
