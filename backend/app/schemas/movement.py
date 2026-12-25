"""Pydantic schemas for M06 Robot Movement and Control.

Command requests use a strict schema (extra fields forbidden, finite integers)
and server-side limits. The speed field is a PWM duty percentage bounded by
the configured software range; it is not an electrical motor rating.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.common import UtcDatetime

MESSAGE_ID_PATTERN = r"^[A-Za-z0-9_.:-]{8,64}$"
REQUEST_ID_PATTERN = r"^[A-Za-z0-9_.:-]{8,64}$"
MOVEMENT_SCHEMA_VERSIONS = Literal["1"]
MovementDirection = Literal["forward", "backward", "left", "right"]
MovementAction = Literal[
    "forward", "backward", "left", "right", "stop", "emergency_stop"
]
MovementStatus = Literal[
    "accepted",
    "dispatched",
    "acknowledged",
    "completed",
    "rejected",
    "failed",
    "timed_out",
    "cancelled",
    "stopped_safety",
]
DispatchStatus = Literal[
    "not_integrated", "dispatched", "failed", "not_dispatched"
]
AckStatus = Literal["accepted", "executed", "rejected", "failed"]
MovementEventType = Literal["obstacle_stop", "obstacle_clear"]
MovementSource = Literal["measured", "simulated"]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


# ---------------------------------------------------------------------------
# Command requests
# ---------------------------------------------------------------------------


class MovementCommandRequest(_StrictModel):
    action: MovementDirection
    speed_percent: int = Field(ge=1, le=100)
    duration_seconds: int = Field(ge=1, le=300)
    request_id: str | None = Field(default=None, pattern=REQUEST_ID_PATTERN)


class MovementStopRequest(_StrictModel):
    request_id: str | None = Field(default=None, pattern=REQUEST_ID_PATTERN)


class EmergencyStopRequest(_StrictModel):
    reason: str | None = Field(default=None, min_length=1, max_length=200)
    request_id: str | None = Field(default=None, pattern=REQUEST_ID_PATTERN)


class EmergencyStopResetRequest(_StrictModel):
    current_password: str = Field(min_length=1, max_length=1024)
    reason: str | None = Field(default=None, min_length=1, max_length=200)


# ---------------------------------------------------------------------------
# Device-facing requests
# ---------------------------------------------------------------------------


class MovementAckRequest(_StrictModel):
    schema_version: MOVEMENT_SCHEMA_VERSIONS
    msg_id: str = Field(pattern=MESSAGE_ID_PATTERN)
    ts: UtcDatetime
    status: AckStatus
    reason: str | None = Field(default=None, min_length=1, max_length=100)

    @model_validator(mode="after")
    def _reason_required_for_failures(self) -> "MovementAckRequest":
        if self.status in ("rejected", "failed") and not self.reason:
            raise ValueError(
                "reason is required when status is 'rejected' or 'failed'"
            )
        return self


class MovementEventRequest(_StrictModel):
    schema_version: MOVEMENT_SCHEMA_VERSIONS
    msg_id: str = Field(pattern=MESSAGE_ID_PATTERN)
    ts: UtcDatetime
    source: MovementSource
    event_type: MovementEventType


# ---------------------------------------------------------------------------
# Responses
# ---------------------------------------------------------------------------


class MovementCommandResponse(BaseModel):
    command_id: str
    robot_uid: str
    device_id: str
    action: MovementAction
    speed_percent: int | None
    duration_seconds: int | None
    status: MovementStatus
    reason: str | None
    request_id: str | None
    transport: str
    dispatch_status: DispatchStatus
    execution_confirmed: bool
    expires_at: UtcDatetime
    dispatched_at: UtcDatetime | None
    acknowledged_at: UtcDatetime | None
    finished_at: UtcDatetime | None
    created_at: UtcDatetime
    updated_at: UtcDatetime


class MovementCommandListResponse(BaseModel):
    generated_at: UtcDatetime
    robot_uid: str
    items: list[MovementCommandResponse]
    total: int
    limit: int
    offset: int


class RobotControlStateResponse(BaseModel):
    generated_at: UtcDatetime
    robot_uid: str
    robot_name: str
    device_id: str
    device_name: str
    robot_status: str
    robot_operational_status: str
    device_status: str
    device_online: bool
    control_available: bool
    blocked_reasons: list[str]
    emergency_stop_active: bool
    emergency_stop_at: UtcDatetime | None
    emergency_stop_reason: str | None
    obstacle_stop_active: bool
    obstacle_stop_at: UtcDatetime | None
    transport: str
    delivery_available: bool


class EmergencyStopResponse(BaseModel):
    command: MovementCommandResponse
    control_state: RobotControlStateResponse


class MovementEventResponse(BaseModel):
    accepted: bool = True
    device_id: str
    robot_uid: str | None
    message_id: str
    event_type: MovementEventType
    recorded_at: UtcDatetime
    received_at: UtcDatetime
    obstacle_stop_active: bool | None


class MovementAckResponse(BaseModel):
    accepted: bool = True
    device_id: str
    command_id: str
    message_id: str
    status: MovementStatus
