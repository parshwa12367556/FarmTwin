"""Pydantic schemas for M02 device management, associations, heartbeat and credentials."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

FIRMWARE_PATTERN = r"^[A-Za-z0-9._+-]{1,50}$"
MESSAGE_ID_PATTERN = r"^[A-Za-z0-9_.:-]{8,64}$"
DEVICE_TYPES = Literal["rover", "simulator"]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DeviceCreateRequest(_StrictModel):
    name: str = Field(min_length=1, max_length=100)
    device_type: DEVICE_TYPES = "rover"
    description: str | None = Field(default=None, max_length=500)
    firmware_version: str | None = Field(
        default=None, max_length=50, pattern=FIRMWARE_PATTERN
    )
    configuration: dict | None = None
    robot_uid: str | None = Field(default=None, min_length=3, max_length=32)
    current_password: str = Field(min_length=1, max_length=1024)


class DeviceUpdateRequest(_StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    firmware_version: str | None = Field(
        default=None, max_length=50, pattern=FIRMWARE_PATTERN
    )
    configuration: dict | None = None
    current_password: str = Field(min_length=1, max_length=1024)


class DeviceStatusUpdateRequest(_StrictModel):
    status: Literal["active", "inactive"]
    current_password: str = Field(min_length=1, max_length=1024)


class CurrentPasswordRequest(_StrictModel):
    current_password: str = Field(min_length=1, max_length=1024)


class DeviceRevokeCredentialRequest(_StrictModel):
    current_password: str = Field(min_length=1, max_length=1024)
    reason: str | None = Field(default=None, min_length=1, max_length=100)


class DeviceResponse(BaseModel):
    device_id: str
    name: str
    device_type: str
    description: str | None
    firmware_version: str | None
    configuration: dict | None
    status: str
    online: bool
    connectivity_status: Literal["online", "offline"]
    last_seen_at: datetime | None
    robot_uid: str | None
    robot_name: str | None
    has_active_credential: bool
    created_at: datetime
    updated_at: datetime


class DeviceRegistrationResponse(DeviceResponse):
    """Returned only at device registration; the secret is shown once."""

    device_secret: str


class DeviceListResponse(BaseModel):
    items: list[DeviceResponse]
    total: int
    limit: int
    offset: int


class DeviceCredentialSecretResponse(BaseModel):
    device_id: str
    device_secret: str
    created_at: datetime


class DeviceCredentialResponse(BaseModel):
    status: Literal["active", "revoked"]
    created_at: datetime
    last_used_at: datetime | None
    revoked_at: datetime | None
    revoked_reason: str | None


class DeviceCredentialListResponse(BaseModel):
    device_id: str
    items: list[DeviceCredentialResponse]
    total: int


class DeviceStatusResponse(BaseModel):
    device_id: str
    online: bool
    connectivity_status: Literal["online", "offline"]
    registration_status: str
    last_seen_at: datetime | None
    seconds_since_last_seen: int | None
    heartbeat_timeout_seconds: int
    firmware_version: str | None
    robot_uid: str | None
    robot_name: str | None


class HeartbeatRequest(_StrictModel):
    message_id: str = Field(pattern=MESSAGE_ID_PATTERN)
    device_timestamp: datetime | None = None
    firmware_version: str | None = Field(
        default=None, max_length=50, pattern=FIRMWARE_PATTERN
    )


class HeartbeatResponse(BaseModel):
    accepted: bool = True
    device_id: str
    received_at: datetime
    online: bool = True
    connectivity_status: Literal["online"] = "online"
    last_seen_at: datetime
    firmware_version: str | None


class HeartbeatHistoryItem(BaseModel):
    message_id: str
    received_at: datetime
    device_timestamp: datetime | None
    firmware_version: str | None


class HeartbeatHistoryResponse(BaseModel):
    items: list[HeartbeatHistoryItem]
    total: int
    limit: int
    offset: int


class AssociationCreateRequest(_StrictModel):
    robot_uid: str = Field(min_length=3, max_length=32)
    current_password: str = Field(min_length=1, max_length=1024)


class AssociationReleaseRequest(_StrictModel):
    current_password: str = Field(min_length=1, max_length=1024)
    reason: str | None = Field(default=None, min_length=1, max_length=100)


class AssociationReplaceRequest(_StrictModel):
    new_device_id: str = Field(min_length=3, max_length=32)
    current_password: str = Field(min_length=1, max_length=1024)


class AssociationResponse(BaseModel):
    robot_uid: str
    robot_name: str
    device_id: str
    device_name: str
    status: Literal["active", "released"]
    assigned_at: datetime
    released_at: datetime | None
    release_reason: str | None


class AssociationListResponse(BaseModel):
    items: list[AssociationResponse]
    total: int
    limit: int
    offset: int
