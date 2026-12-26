"""M12 IoT and Communication Management models."""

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
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, utcnow


class IotMessage(Base):
    __tablename__ = "iot_messages"
    __table_args__ = (
        UniqueConstraint("device_id", "direction", "message_id", name="uq_iot_msg_device_dir_id"),
        CheckConstraint("direction IN ('inbound','outbound')", name="iot_msg_direction_valid"),
        CheckConstraint("protocol IN ('mqtt','http','sse')", name="iot_msg_protocol_valid"),
        CheckConstraint(
            "status IN ('received','published','acknowledged','rejected','failed')",
            name="iot_msg_status_valid",
        ),
        CheckConstraint("payload_size_bytes >= 0", name="iot_msg_size_nonneg"),
        Index("ix_iot_messages_topic_received", "topic", "received_at"),
        Index("ix_iot_messages_device_received", "device_id", "received_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"), nullable=True, index=True)
    direction: Mapped[str] = mapped_column(String(12), nullable=False)
    protocol: Mapped[str] = mapped_column(String(12), nullable=False)
    topic: Mapped[str] = mapped_column(String(200), nullable=False)
    message_id: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class IotBrokerStatus(TimestampMixin, Base):
    __tablename__ = "iot_broker_status"
    __table_args__ = (
        UniqueConstraint("broker_name", name="uq_iot_broker_name"),
        CheckConstraint("port >= 1 AND port <= 65535", name="iot_broker_port_range"),
        CheckConstraint(
            "status IN ('connected','disconnected','degraded','not_integrated')",
            name="iot_broker_status_valid",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    broker_name: Mapped[str] = mapped_column(String(64), nullable=False)
    host: Mapped[str | None] = mapped_column(String(255), nullable=True)
    port: Mapped[int] = mapped_column(Integer, nullable=False, default=8883)
    tls_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="not_integrated")
    last_connected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error: Mapped[str | None] = mapped_column(String(255), nullable=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
