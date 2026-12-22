"""Role and permission schemas (M01)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class RoleCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=50, pattern=r"^[a-z][a-z0-9_-]*$")
    description: str | None = Field(default=None, max_length=255)


class RoleUpdateRequest(BaseModel):
    description: str | None = Field(default=None, max_length=255)
    is_active: bool | None = None
    current_password: str | None = Field(default=None, max_length=1024)


class RoleResponse(ORMModel):
    id: int
    name: str
    description: str | None
    is_system: bool
    is_active: bool
    permissions: list[str]
    created_at: datetime
    updated_at: datetime


class RoleListResponse(BaseModel):
    items: list[RoleResponse]
    total: int


class RolePermissionsUpdateRequest(BaseModel):
    permissions: list[str] = Field(min_length=1, max_length=200)
    current_password: str | None = Field(default=None, max_length=1024)


class RolePermissionsResponse(BaseModel):
    role_id: int
    role: str
    permissions: list[str]


class PermissionResponse(ORMModel):
    id: int
    name: str
    resource: str
    action: str
    description: str | None


class PermissionListResponse(BaseModel):
    items: list[PermissionResponse]
    total: int
