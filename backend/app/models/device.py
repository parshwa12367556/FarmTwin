"""Device, credential, association and heartbeat history models (M02)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, utcnow

DEVICE_STATUSES = ("active", "inactive")
DEVICE_TYPES = ("rover", "simulator")


class Device(TimestampMixin, Base):
    __tablename__ = "devices"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active','inactive')",
            name="status_valid",
        ),
        CheckConstraint(
            "device_type IN ('rover','simulator')",
            name="device_type_valid",
        ),
        Index("ix_devices_status", "status"),
        Index("ix_devices_type", "device_type"),
        Index("ix_devices_last_seen", "last_seen_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    device_type: Mapped[str] = mapped_column(
        String(20), default="rover", nullable=False
    )
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    firmware_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    configuration_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False
    )
    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    credentials: Mapped[list["DeviceCredential"]] = relationship(
        back_populates="device", cascade="all, delete-orphan", lazy="selectin"
    )
    associations: Mapped[list["RobotDeviceAssociation"]] = relationship(
        back_populates="device", lazy="selectin"
    )
    heartbeats: Mapped[list["DeviceHeartbeatHistory"]] = relationship(
        back_populates="device", cascade="all, delete-orphan"
    )

    @property
    def active_association(self) -> "RobotDeviceAssociation | None":
        for link in self.associations:
            if link.released_at is None:
                return link
        return None

    @property
    def active_credential(self) -> "DeviceCredential | None":
        for credential in self.credentials:
            if credential.revoked_at is None:
                return credential
        return None


class RobotDeviceAssociation(Base):
    __tablename__ = "robot_device_associations"
    __table_args__ = (
        Index(
            "uq_robot_device_assoc_active_device",
            "device_id",
            unique=True,
            sqlite_where=text("released_at IS NULL"),
            postgresql_where=text("released_at IS NULL"),
        ),
        Index(
            "ix_robot_device_assoc_robot",
            "robot_id",
            "assigned_at",
        ),
        Index(
            "ix_robot_device_assoc_device",
            "device_id",
            "assigned_at",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    robot_id: Mapped[int] = mapped_column(
        ForeignKey("robots.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    assigned_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    released_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    release_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)

    robot: Mapped["Robot"] = relationship(back_populates="device_associations")
    device: Mapped["Device"] = relationship(back_populates="associations")

    @property
    def is_active(self) -> bool:
        return self.released_at is None


class DeviceCredential(Base):
    __tablename__ = "device_credentials"
    __table_args__ = (
        Index(
            "uq_device_credentials_active_device",
            "device_id",
            unique=True,
            sqlite_where=text("revoked_at IS NULL"),
            postgresql_where=text("revoked_at IS NULL"),
        ),
        Index(
            "ix_device_credentials_device_created",
            "device_id",
            "created_at",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    secret_hash: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    last_used_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    revoked_reason: Mapped[str | None] = mapped_column(String(100), nullable=True)
    revoked_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    device: Mapped["Device"] = relationship(back_populates="credentials")

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None


class DeviceHeartbeatHistory(Base):
    __tablename__ = "device_heartbeat_history"
    __table_args__ = (
        UniqueConstraint(
            "device_id",
            "message_id",
            name="uq_device_heartbeat_device_message",
        ),
        Index(
            "ix_device_heartbeat_device_received",
            "device_id",
            "received_at",
        ),
        Index("ix_device_heartbeat_received", "received_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    message_id: Mapped[str] = mapped_column(String(64), nullable=False)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    device_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    firmware_version: Mapped[str | None] = mapped_column(String(50), nullable=True)
    source_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)

    device: Mapped["Device"] = relationship(back_populates="heartbeats")


from app.models.robot import Robot  # noqa: E402
