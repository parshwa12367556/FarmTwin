"""M08 Smart Irrigation Management models."""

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


class IrrigationEvent(Base):
    __tablename__ = "irrigation_events"
    __table_args__ = (
        UniqueConstraint("command_id", name="uq_irrigation_events_command_id"),
        CheckConstraint(
            "action IN ('start','stop','auto_start','auto_stop')",
            name="irr_event_action_valid",
        ),
        CheckConstraint(
            "mode IN ('manual','scheduled','auto')",
            name="irr_event_mode_valid",
        ),
        CheckConstraint(
            "status IN ('accepted','dispatched','acknowledged','completed','rejected','failed','timed_out','cancelled','stopped_safety')",
            name="irr_event_status_valid",
        ),
        CheckConstraint(
            "source IN ('measured','simulated','manual','system')",
            name="irr_event_source_valid",
        ),
        CheckConstraint(
            "duration_seconds IS NULL OR (duration_seconds >= 1 AND duration_seconds <= 3600)",
            name="irr_event_duration_range",
        ),
        CheckConstraint(
            "water_liters IS NULL OR water_liters >= 0",
            name="irr_event_water_nonneg",
        ),
        Index("ix_irrigation_events_device_created", "device_id", "created_at"),
        Index("ix_irrigation_events_robot_created", "robot_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    command_id: Mapped[str] = mapped_column(String(48), nullable=False)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    robot_id: Mapped[int | None] = mapped_column(ForeignKey("robots.id", ondelete="SET NULL"), nullable=True, index=True)
    farm_zone_id: Mapped[int | None] = mapped_column(ForeignKey("farm_zones.id", ondelete="SET NULL"), nullable=True, index=True)
    requested_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    mode: Mapped[str] = mapped_column(String(16), nullable=False, default="manual")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="accepted")
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="manual")
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    water_liters: Mapped[float | None] = mapped_column(Float, nullable=True)
    reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class IrrigationSchedule(TimestampMixin, Base):
    __tablename__ = "irrigation_schedules"
    __table_args__ = (
        UniqueConstraint("device_id", "name", name="uq_irrigation_schedule_device_name"),
        CheckConstraint(
            "duration_seconds >= 1 AND duration_seconds <= 3600",
            name="irr_sched_duration_range",
        ),
        CheckConstraint(
            "min_moisture_percent IS NULL OR (min_moisture_percent >= 0 AND min_moisture_percent <= 100)",
            name="irr_sched_min_moist_range",
        ),
        CheckConstraint(
            "max_moisture_percent IS NULL OR (max_moisture_percent >= 0 AND max_moisture_percent <= 100)",
            name="irr_sched_max_moist_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_zone_id: Mapped[int | None] = mapped_column(ForeignKey("farm_zones.id", ondelete="SET NULL"), nullable=True, index=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    start_time_utc: Mapped[str] = mapped_column(String(8), nullable=False)
    days_of_week: Mapped[str] = mapped_column(String(32), nullable=False, default="mon,tue,wed,thu,fri,sat,sun")
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    min_moisture_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_moisture_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class IrrigationSetting(TimestampMixin, Base):
    __tablename__ = "irrigation_settings"
    __table_args__ = (
        UniqueConstraint("device_id", name="uq_irrigation_settings_device"),
        CheckConstraint(
            "min_moisture_percent IS NULL OR (min_moisture_percent >= 0 AND min_moisture_percent <= 100)",
            name="irr_set_min_moist_range",
        ),
        CheckConstraint(
            "max_moisture_percent IS NULL OR (max_moisture_percent >= 0 AND max_moisture_percent <= 100)",
            name="irr_set_max_moist_range",
        ),
        CheckConstraint(
            "max_duration_seconds >= 1 AND max_duration_seconds <= 3600",
            name="irr_set_max_duration_range",
        ),
        CheckConstraint("cooldown_seconds >= 0", name="irr_set_cooldown_nonneg"),
        CheckConstraint(
            "min_tank_level_percent >= 0 AND min_tank_level_percent <= 100",
            name="irr_set_min_tank_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    auto_mode_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    min_moisture_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_moisture_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    cooldown_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    rain_lockout_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    min_tank_level_percent: Mapped[float] = mapped_column(Float, nullable=False, default=15.0)
    updated_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
