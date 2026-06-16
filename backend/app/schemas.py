"""Pydantic request / response schemas."""
from __future__ import annotations

from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


# ── Project ───────────────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    """Payload for registering a new project."""

    name: str = Field(..., min_length=1, max_length=256, description="Human-readable project name")
    path: str = Field(..., min_length=1, max_length=4096, description="Path to project root directory")
    language: str = Field("Unknown", max_length=64)
    description: str = Field("", max_length=2048)
    tags: list[str] = Field(default_factory=list)

    @field_validator("name")
    @classmethod
    def name_not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("name must not be blank")
        return v

    @field_validator("path")
    @classmethod
    def no_path_traversal(cls, v: str) -> str:
        v = v.strip()
        parts = v.replace("\\", "/").split("/")
        if ".." in parts:
            raise ValueError("path traversal (..) is not allowed")
        return v

    @field_validator("tags", mode="before")
    @classmethod
    def coerce_tags_string(cls, v: object) -> list[str]:
        """Accept a comma-separated string or a list."""
        if isinstance(v, str):
            return [t.strip() for t in v.split(",") if t.strip()]
        return v  # type: ignore[return-value]


class ProjectOut(BaseModel):
    """Project as returned by the API."""

    id: str
    name: str
    path: str
    language: str
    description: str
    tags: list[str]
    registered: date
    is_sample: bool

    model_config = {"from_attributes": True}


# ── File tree ─────────────────────────────────────────────────────────────────

class TreeNode(BaseModel):
    """A single node in the file tree (file or directory)."""

    name: str
    type: Literal["file", "dir"]
    size: Optional[int] = None
    children: Optional[list["TreeNode"]] = None


class TreeStats(BaseModel):
    total_files: int
    total_dirs: int
    total_size_bytes: int


class TreeResponse(BaseModel):
    source: Literal["filesystem", "sample", "empty"]
    tree: TreeNode
    stats: TreeStats


# ── Health ────────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str
    version: str
    db: str
    project_count: int
