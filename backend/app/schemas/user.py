"""User management schemas (M01)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.common import ORMModel

_USERNAME_PATTERN = r"^[A-Za-z0-9_.-]+$"


class UserCreateRequest(BaseModel):
    username: str = Field(min_length=3, max_length=50, pattern=_USERNAME_PATTERN)
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, max_length=100)
    password: str = Field(min_length=1, max_length=1024)
    role: str = Field(default="viewer", min_length=1, max_length=50)


class UserUpdateRequest(BaseModel):
    email: EmailStr | None = None
    full_name: str | None = Field(default=None, max_length=100)
    role: str | None = Field(default=None, min_length=1, max_length=50)
    current_password: str | None = Field(default=None, max_length=1024)


class UserStatusUpdateRequest(BaseModel):
    status: Literal["active", "disabled", "suspended"]
    current_password: str = Field(min_length=1, max_length=1024)


class AdminPasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=1024)


class UserResponse(ORMModel):
    id: int
    username: str
    email: str | None
    full_name: str | None
    role: str
    status: str
    mfa_enabled: bool
    last_login_at: datetime | None
    last_login_ip: str | None
    created_at: datetime
    updated_at: datetime


class UserListResponse(BaseModel):
    items: list[UserResponse]
    total: int
    limit: int
    offset: int
