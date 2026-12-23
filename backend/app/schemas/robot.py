"""Pydantic schemas for M02 robot management."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

OPERATIONAL_STATUS = Literal["idle", "operating", "maintenance", "fault"]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class RobotCreateRequest(_StrictModel):
    name: str = Field(min_length=1, max_length=100)
    model: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    operational_status: OPERATIONAL_STATUS = "idle"
    current_password: str = Field(min_length=1, max_length=1024)


class RobotUpdateRequest(_StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    model: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    current_password: str = Field(min_length=1, max_length=1024)


class RobotStatusUpdateRequest(_StrictModel):
    status: Literal["active", "inactive"]
    current_password: str = Field(min_length=1, max_length=1024)


class RobotOperationalStatusUpdateRequest(_StrictModel):
    operational_status: OPERATIONAL_STATUS
    current_password: str = Field(min_length=1, max_length=1024)


class RobotResponse(BaseModel):
    robot_uid: str
    name: str
    model: str | None
    description: str | None
    status: str
    operational_status: str
    created_at: datetime
    updated_at: datetime


class RobotListResponse(BaseModel):
    items: list[RobotResponse]
    total: int
    limit: int
    offset: int


class RobotUserAssignRequest(_StrictModel):
    user_id: int = Field(ge=1)
    current_password: str = Field(min_length=1, max_length=1024)


class RobotUserResponse(BaseModel):
    robot_uid: str
    user_id: int
    username: str
    role: str
    assigned_at: datetime


class RobotUserListResponse(BaseModel):
    items: list[RobotUserResponse]
    total: int


class RobotUserRemoveRequest(_StrictModel):
    current_password: str = Field(min_length=1, max_length=1024)
