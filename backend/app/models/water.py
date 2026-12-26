"""M09 Water Tank and Flow Management models."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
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


class WaterTankReading(Base):
    __tablename__ = "water_tank_readings"
    __table_args__ = (
        UniqueConstraint("device_id", "message_id", name="uq_water_tank_device_msg"),
        CheckConstraint(
            "tank_level_percent >= 0 AND tank_level_percent <= 100",
            name="water_tank_level_range",
        ),
        CheckConstraint("water_liters IS NULL OR water_liters >= 0", name="water_tank_liters_nonneg"),
        CheckConstraint(
            "tank_capacity_liters IS NULL OR tank_capacity_liters > 0",
            name="water_tank_capacity_pos",
        ),
        CheckConstraint("source IN ('measured','simulated')", name="water_tank_source_valid"),
        Index("ix_water_tank_device_received", "device_id", "received_at"),
        Index("ix_water_tank_received", "received_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    message_id: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1")
    tank_level_percent: Mapped[float] = mapped_column(Float, nullable=False)
    water_liters: Mapped[float | None] = mapped_column(Float, nullable=True)
    tank_capacity_liters: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="measured")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class WaterFlowReading(Base):
    __tablename__ = "water_flow_readings"
    __table_args__ = (
        UniqueConstraint("device_id", "message_id", name="uq_water_flow_device_msg"),
        CheckConstraint("flow_rate_lpm >= 0", name="water_flow_rate_nonneg"),
        CheckConstraint("total_liters IS NULL OR total_liters >= 0", name="water_flow_total_nonneg"),
        CheckConstraint("source IN ('measured','simulated')", name="water_flow_source_valid"),
        Index("ix_water_flow_device_received", "device_id", "received_at"),
        Index("ix_water_flow_received", "received_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    message_id: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1")
    flow_rate_lpm: Mapped[float] = mapped_column(Float, nullable=False)
    total_liters: Mapped[float | None] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="measured")
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class WaterThreshold(TimestampMixin, Base):
    __tablename__ = "water_thresholds"
    __table_args__ = (
        UniqueConstraint("device_id", name="uq_water_thresholds_device"),
        CheckConstraint(
            "min_tank_level_percent IS NULL OR (min_tank_level_percent >= 0 AND min_tank_level_percent <= 100)",
            name="water_thr_min_level_range",
        ),
        CheckConstraint(
            "critical_tank_level_percent IS NULL OR (critical_tank_level_percent >= 0 AND critical_tank_level_percent <= 100)",
            name="water_thr_crit_level_range",
        ),
        CheckConstraint(
            "max_flow_rate_lpm IS NULL OR max_flow_rate_lpm >= 0",
            name="water_thr_max_flow_nonneg",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    min_tank_level_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    critical_tank_level_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_flow_rate_lpm: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
