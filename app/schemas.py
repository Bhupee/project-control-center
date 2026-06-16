"""Pydantic schemas for request/response validation."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, field_validator


# ── Project ───────────────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    name: str
    path: str
    project_type: str = "General"
    description: str = ""
    tags: str = ""

    @field_validator("name")
    @classmethod
    def name_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("name is required")
        return v.strip()

    @field_validator("path")
    @classmethod
    def path_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("path is required")
        return v.strip()


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    project_type: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[str] = None
    is_active: Optional[bool] = None


class ProjectOut(BaseModel):
    id: int
    name: str
    path: str
    project_type: str
    description: str
    tags: str
    created_at: datetime
    updated_at: datetime
    last_scanned_at: Optional[datetime]
    is_active: bool

    model_config = {"from_attributes": True}


# ── Settings ──────────────────────────────────────────────────────────────────

class SettingUpdate(BaseModel):
    value: str


# ── Scan result helpers ────────────────────────────────────────────────────────

class FileNode(BaseModel):
    name: str
    relative_path: str
    is_dir: bool
    size: int = 0
    modified: Optional[str] = None
    is_important: bool = False
    is_protected: bool = False
    children: list["FileNode"] = []

    model_config = {"from_attributes": True}


class TaskItem(BaseModel):
    project_id: int
    project_name: str
    marker: str
    priority: str
    file_path: str
    line_number: int
    text: str
    modified_at: Optional[str] = None


class GitStatus(BaseModel):
    is_git_repo: bool = False
    branch: str = ""
    is_clean: bool = True
    modified_count: int = 0
    untracked_count: int = 0
    ahead: int = 0
    behind: int = 0
    latest_hash: str = ""
    latest_message: str = ""
    latest_date: str = ""
    recent_commits: list[dict] = []
    remote_url: str = ""
    status_lines: list[dict] = []
    error: str = ""
