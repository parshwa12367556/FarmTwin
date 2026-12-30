"""Robot movement command, control state and safety event models (M06).

M06 stores manual movement commands (forward, backward, left, right, stop,
emergency stop) for a robot's associated M02 device. The backend command
lifecycle is separate from physical execution: a stored command is never proof
that the rover moved. No MQTT/M12 transport is implemented yet, so commands
stay in the accepted state with dispatch status ``not_integrated`` unless an
approved transport adapter is installed.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, utcnow

MOVEMENT_SCHEMA_VERSION = "1"
COMMAND_ID_PREFIX = "cmd-"

MOVEMENT_DIRECTIONS = ("forward", "backward", "left", "right")
MOVEMENT_ACTIONS = (*MOVEMENT_DIRECTIONS, "stop", "emergency_stop")
MOVEMENT_STATUSES = (
    "accepted",
    "dispatched",
    "acknowledged",
    "completed",
    "rejected",
    "failed",
    "timed_out",
    "cancelled",
    "stopped_safety",
)
# Statuses that keep a movement command open for the one-active-command rule.
ACTIVE_MOVEMENT_STATUSES = ("accepted", "dispatched")
# Statuses a device ACK can still change.
ACKNOWLEDGEABLE_STATUSES = ("dispatched", "acknowledged")
MOVEMENT_EVENT_TYPES = ("obstacle_stop", "obstacle_clear")
MOVEMENT_SOURCES = ("measured", "simulated")

# Absolute database bounds. The configured software limits
# (FT_MOVEMENT_MIN_SPEED_PERCENT, FT_MOVEMENT_MAX_SPEED_PERCENT,
# FT_MOVEMENT_MAX_DURATION_SECONDS) are enforced by the service and may be
# stricter. These are PWM duty percentages and duration seconds chosen for
# the backend, not electrical motor ratings.
SPEED_MIN_PERCENT = 1
SPEED_MAX_PERCENT = 100
DURATION_MIN_SECONDS = 1
DURATION_MAX_SECONDS = 300

_MOVE_ACTIONS_SQL = "('forward','backward','left','right')"
_STOP_ACTIONS_SQL = "('stop','emergency_stop')"
_STATUSES_SQL = "('accepted','dispatched','acknowledged','completed','rejected','failed','timed_out','cancelled','stopped_safety')"


class MovementCommand(TimestampMixin, Base):
    __tablename__ = "movement_commands"
    __table_args__ = (
        UniqueConstraint("command_id", name="uq_movement_commands_command_id"),
        UniqueConstraint(
            "device_id",
            "request_id",
            name="uq_movement_commands_device_request",
        ),
        UniqueConstraint(
            "device_id",
            "ack_message_id",
            name="uq_movement_commands_device_ack",
        ),
        CheckConstraint(
            f"action IN {_MOVE_ACTIONS_SQL} OR action IN {_STOP_ACTIONS_SQL}",
            name="action_valid",
        ),
        CheckConstraint(
            f"status IN {_STATUSES_SQL}",
            name="status_valid",
        ),
        CheckConstraint(
            "speed_percent IS NULL OR "
            "(speed_percent >= 1 AND speed_percent <= 100)",
            name="speed_range",
        ),
        CheckConstraint(
            "duration_seconds IS NULL OR "
            "(duration_seconds >= 1 AND duration_seconds <= 300)",
            name="duration_range",
        ),
        CheckConstraint(
            "(action IN ('forward','backward','left','right') "
            "AND speed_percent IS NOT NULL AND duration_seconds IS NOT NULL) "
            "OR (action IN ('stop','emergency_stop') "
            "AND speed_percent IS NULL AND duration_seconds IS NULL)",
            name="action_parameters_valid",
        ),
        Index(
            "uq_movement_commands_active_move",
            "device_id",
            unique=True,
            sqlite_where=text(
                "action IN ('forward','backward','left','right') "
                "AND status IN ('accepted','dispatched')"
            ),
            postgresql_where=text(
                "action IN ('forward','backward','left','right') "
                "AND status IN ('accepted','dispatched')"
            ),
        ),
        Index(
            "ix_movement_commands_device_created",
            "device_id",
            "created_at",
        ),
        Index(
            "ix_movement_commands_robot_created",
            "robot_id",
            "created_at",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    command_id: Mapped[str] = mapped_column(String(48), nullable=False)
    robot_id: Mapped[int] = mapped_column(
        ForeignKey("robots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requested_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    speed_percent: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(100), nullable=True)
    request_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    transport_name: Mapped[str] = mapped_column(String(32), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    dispatched_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    ack_message_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    @property
    def execution_confirmed(self) -> bool:
        """True only when the device explicitly reported ``executed``."""
        return self.status == "completed"


class RobotControlState(TimestampMixin, Base):
    __tablename__ = "robot_control_states"
    __table_args__ = (
        UniqueConstraint(
            "robot_id", name="uq_robot_control_states_robot_id"
        ),
        CheckConstraint(
            "emergency_stop_active IN (true, false)",
            name="emergency_stop_active_valid",
        ),
        CheckConstraint(
            "obstacle_stop_active IN (true, false)",
            name="obstacle_stop_active_valid",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    robot_id: Mapped[int] = mapped_column(
        ForeignKey("robots.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    emergency_stop_active: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    emergency_stop_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    emergency_stop_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    emergency_stop_reason: Mapped[str | None] = mapped_column(
        String(200), nullable=True
    )
    obstacle_stop_active: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    obstacle_stop_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class MovementSafetyEvent(Base):
    __tablename__ = "movement_safety_events"
    __table_args__ = (
        UniqueConstraint(
            "device_id",
            "message_id",
            name="uq_movement_safety_event_device_message",
        ),
        CheckConstraint(
            "event_type IN ('obstacle_stop','obstacle_clear')",
            name="event_type_valid",
        ),
        Index(
            "ix_movement_safety_events_device_received",
            "device_id",
            "received_at",
        ),
        Index("ix_movement_safety_events_received", "received_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    message_id: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False)
    event_type: Mapped[str] = mapped_column(String(20), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
