"""Pydantic schemas for forms and API responses."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    name: str = Field(min_length=1)
    path: str = Field(min_length=1)
    project_type: str = "General"
    description: str = ""
    tags: str = ""


class ProjectUpdate(BaseModel):
    name: str = Field(min_length=1)
    project_type: str = "General"
    description: str = ""
    tags: str = ""
    is_active: bool = True


class SettingsUpdate(BaseModel):
    app_title: str = "Project Control Center"
    ignored_folders: str = ""
    protected_patterns: str = ""
    max_preview_size: int = 1_048_576
    allowed_text_extensions: str = ""


class TaskItem(BaseModel):
    project_id: int
    project_name: str
    marker: str
    priority: str
    file_path: str
    line_number: int
    text: str
    modified_at: str | None = None


class GitStatus(BaseModel):
    is_git_repo: bool = False
    branch: str | None = None
    is_clean: bool = True
    modified_count: int = 0
    untracked_count: int = 0
    ahead: int = 0
    behind: int = 0
    latest_commit_hash: str | None = None
    latest_commit_message: str | None = None
    latest_commit_date: str | None = None
    recent_commits: list[dict[str, Any]] = Field(default_factory=list)
    remote_origin: str | None = None
    error: str | None = None


class ScanResult(BaseModel):
    file_count: int = 0
    folder_count: int = 0
    tree: dict[str, Any] | None = None
    important_files: list[dict[str, Any]] = Field(default_factory=list)
    recent_files: list[dict[str, Any]] = Field(default_factory=list)
    protected_files: list[dict[str, Any]] = Field(default_factory=list)
    path_exists: bool = False
    path_error: str | None = None
