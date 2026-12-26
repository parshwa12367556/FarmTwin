"""M10 Battery and Solar Power Management models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, utcnow


class PowerReading(Base):
    __tablename__ = "power_readings"
    __table_args__ = (
        UniqueConstraint("device_id", "message_id", name="uq_power_reading_device_msg"),
        CheckConstraint(
            "battery_percent IS NULL OR (battery_percent >= 0 AND battery_percent <= 100)",
            name="power_battery_pct_range",
        ),
        CheckConstraint(
            "battery_voltage IS NULL OR battery_voltage >= 0",
            name="power_battery_volt_nonneg",
        ),
        CheckConstraint(
            "solar_voltage IS NULL OR solar_voltage >= 0",
            name="power_solar_volt_nonneg",
        ),
        CheckConstraint(
            "solar_current_a IS NULL OR solar_current_a >= 0",
            name="power_solar_curr_nonneg",
        ),
        CheckConstraint("source IN ('measured','simulated')", name="power_source_valid"),
        Index("ix_power_readings_device_received", "device_id", "received_at"),
        Index("ix_power_readings_robot_received", "robot_id", "received_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    robot_id: Mapped[int | None] = mapped_column(ForeignKey("robots.id", ondelete="SET NULL"), nullable=True, index=True)
    message_id: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1")
    battery_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    battery_voltage: Mapped[float | None] = mapped_column(Float, nullable=True)
    battery_current_a: Mapped[float | None] = mapped_column(Float, nullable=True)
    solar_voltage: Mapped[float | None] = mapped_column(Float, nullable=True)
    solar_current_a: Mapped[float | None] = mapped_column(Float, nullable=True)
    solar_charging: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="measured")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class PowerThreshold(TimestampMixin, Base):
    __tablename__ = "power_thresholds"
    __table_args__ = (
        UniqueConstraint("device_id", name="uq_power_thresholds_device"),
        CheckConstraint(
            "low_battery_percent IS NULL OR (low_battery_percent >= 0 AND low_battery_percent <= 100)",
            name="power_thr_low_pct_range",
        ),
        CheckConstraint(
            "critical_battery_percent IS NULL OR (critical_battery_percent >= 0 AND critical_battery_percent <= 100)",
            name="power_thr_crit_pct_range",
        ),
        CheckConstraint(
            "low_voltage IS NULL OR low_voltage >= 0",
            name="power_thr_low_volt_nonneg",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    low_battery_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    critical_battery_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    low_voltage: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
