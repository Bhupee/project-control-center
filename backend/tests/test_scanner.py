"""Unit tests for the read-only filesystem scanner."""
from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from app.services.scanner import compute_tree_stats, scan_tree


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_tree(tmp: Path) -> None:
    """Build a minimal project structure inside *tmp*."""
    (tmp / "src").mkdir()
    (tmp / "src" / "main.py").write_text("# main")
    (tmp / "src" / "utils.py").write_text("# utils")
    (tmp / "tests").mkdir()
    (tmp / "tests" / "test_main.py").write_text("# tests")
    (tmp / "node_modules").mkdir()
    (tmp / "node_modules" / "dep.js").write_text("// should be ignored")
    (tmp / ".git").mkdir()
    (tmp / ".git" / "config").write_text("[core]")
    (tmp / "README.md").write_text("# readme")
    (tmp / "requirements.txt").write_text("fastapi\n")


# ── scan_tree ─────────────────────────────────────────────────────────────────

def test_scan_nonexistent_path():
    result = scan_tree(Path("/nonexistent/path/that/does/not/exist"))
    assert result is None


def test_scan_file():
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "hello.py"
        f.write_text("print('hello')")
        result = scan_tree(f)
        assert result is not None
        assert result["type"] == "file"
        assert result["name"] == "hello.py"
        assert result["size"] > 0


def test_scan_directory_structure():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        _make_tree(root)
        result = scan_tree(root)
        assert result is not None
        assert result["type"] == "dir"
        child_names = {c["name"] for c in result["children"]}
        assert "src" in child_names
        assert "tests" in child_names
        assert "README.md" in child_names
        assert "requirements.txt" in child_names


def test_scan_ignores_node_modules():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        _make_tree(root)
        result = scan_tree(root)
        assert result is not None
        child_names = {c["name"] for c in result["children"]}
        assert "node_modules" not in child_names


def test_scan_ignores_git_dir():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        _make_tree(root)
        result = scan_tree(root)
        assert result is not None
        child_names = {c["name"] for c in result["children"]}
        assert ".git" not in child_names


def test_scan_ignores_dotfiles():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / ".env").write_text("SECRET=nope")
        (root / "app.py").write_text("# app")
        result = scan_tree(root)
        assert result is not None
        child_names = {c["name"] for c in result["children"]}
        assert ".env" not in child_names
        assert "app.py" in child_names


def test_scan_nested_structure():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "a").mkdir()
        (root / "a" / "b").mkdir()
        (root / "a" / "b" / "deep.txt").write_text("deep")
        result = scan_tree(root)
        assert result is not None
        a = next(c for c in result["children"] if c["name"] == "a")
        b = next(c for c in a["children"] if c["name"] == "b")
        deep = next(c for c in b["children"] if c["name"] == "deep.txt")
        assert deep["type"] == "file"


def test_scan_respects_max_depth():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        # Build 5-level deep chain
        current = root
        for i in range(5):
            current = current / f"level{i}"
            current.mkdir()
        (current / "file.txt").write_text("x")

        # With max_depth=2, depth-4 directory should not be in the tree
        result = scan_tree(root, max_depth=2)
        assert result is not None

        def max_depth_found(node, depth=0):
            if node["type"] == "file":
                return depth
            return max(
                (max_depth_found(c, depth + 1) for c in node.get("children", [])),
                default=depth,
            )

        assert max_depth_found(result) <= 2


def test_scan_dirs_sorted_before_files():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "z_dir").mkdir()
        (root / "a_file.txt").write_text("x")
        result = scan_tree(root)
        assert result is not None
        children = result["children"]
        assert children[0]["type"] == "dir"   # dir comes first
        assert children[-1]["type"] == "file"


def test_scan_empty_directory():
    with tempfile.TemporaryDirectory() as d:
        result = scan_tree(Path(d))
        assert result is not None
        assert result["type"] == "dir"
        assert result["children"] == []


# ── compute_tree_stats ────────────────────────────────────────────────────────

def test_stats_file_count():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        _make_tree(root)
        result = scan_tree(root)
        assert result is not None
        stats = compute_tree_stats(result)
        # We have: src/main.py, src/utils.py, tests/test_main.py, README.md, requirements.txt
        assert stats["total_files"] == 5


def test_stats_dir_count():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        _make_tree(root)
        result = scan_tree(root)
        assert result is not None
        stats = compute_tree_stats(result)
        # root + src + tests (node_modules and .git are ignored)
        assert stats["total_dirs"] == 3


def test_stats_size_sum():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        (root / "a.txt").write_bytes(b"x" * 100)
        (root / "b.txt").write_bytes(b"y" * 200)
        result = scan_tree(root)
        assert result is not None
        stats = compute_tree_stats(result)
        assert stats["total_size_bytes"] == 300


def test_stats_on_single_file():
    tree = {"name": "test.py", "type": "file", "size": 512}
    stats = compute_tree_stats(tree)
    assert stats["total_files"] == 1
    assert stats["total_dirs"] == 0
    assert stats["total_size_bytes"] == 512


def test_stats_empty_tree():
    tree = {"name": "root", "type": "dir", "children": []}
    stats = compute_tree_stats(tree)
    assert stats["total_files"] == 0
    assert stats["total_dirs"] == 1
    assert stats["total_size_bytes"] == 0
