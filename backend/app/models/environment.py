"""Environmental telemetry and threshold models (M05).

M05 stores air temperature, relative humidity and rain status from
authenticated devices (FR-M05-01). Readings outside the DHT22 physical range
(-40..80 C, 0..100 %RH) are rejected before storage (FR-M05-04). Thresholds
are stored per device; no alert engine is implemented in M05.
"""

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

ENVIRONMENT_SCHEMA_VERSION = "1"
ENVIRONMENT_SOURCES = ("measured", "simulated")
ENVIRONMENT_FRESHNESS_STATUSES = ("fresh", "stale", "no_data", "disabled")
ENVIRONMENT_RAIN_STATUSES = ("dry", "rain")

# DHT22 physical measurement range (approved hardware specification).
TEMPERATURE_MIN_C = -40.0
TEMPERATURE_MAX_C = 80.0
HUMIDITY_MIN_PERCENT = 0.0
HUMIDITY_MAX_PERCENT = 100.0


class EnvironmentReading(Base):
    __tablename__ = "environment_readings"
    __table_args__ = (
        UniqueConstraint(
            "device_id",
            "message_id",
            name="uq_environment_reading_device_message",
        ),
        CheckConstraint(
            "source IN ('measured','simulated')",
            name="source_valid",
        ),
        CheckConstraint(
            "temperature_c IS NOT NULL OR humidity_percent IS NOT NULL "
            "OR rain_status IS NOT NULL",
            name="at_least_one_value",
        ),
        CheckConstraint(
            "temperature_c IS NULL OR "
            "(temperature_c >= -40 AND temperature_c <= 80)",
            name="temperature_range",
        ),
        CheckConstraint(
            "humidity_percent IS NULL OR "
            "(humidity_percent >= 0 AND humidity_percent <= 100)",
            name="humidity_range",
        ),
        CheckConstraint(
            "rain_status IS NULL OR rain_status IN ('dry','rain')",
            name="rain_status_valid",
        ),
        Index("ix_environment_readings_device_recorded", "device_id", "recorded_at"),
        Index("ix_environment_readings_device_received", "device_id", "received_at"),
        Index("ix_environment_readings_received", "received_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    message_id: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    source: Mapped[str] = mapped_column(String(16), nullable=False)
    temperature_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    rain_status: Mapped[str | None] = mapped_column(String(16), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class EnvironmentThreshold(TimestampMixin, Base):
    __tablename__ = "environment_thresholds"
    __table_args__ = (
        CheckConstraint(
            "temperature_min_c IS NULL OR "
            "(temperature_min_c >= -40 AND temperature_min_c <= 80)",
            name="temperature_min_range",
        ),
        CheckConstraint(
            "temperature_max_c IS NULL OR "
            "(temperature_max_c >= -40 AND temperature_max_c <= 80)",
            name="temperature_max_range",
        ),
        CheckConstraint(
            "humidity_min_percent IS NULL OR "
            "(humidity_min_percent >= 0 AND humidity_min_percent <= 100)",
            name="humidity_min_range",
        ),
        CheckConstraint(
            "humidity_max_percent IS NULL OR "
            "(humidity_max_percent >= 0 AND humidity_max_percent <= 100)",
            name="humidity_max_range",
        ),
        CheckConstraint(
            "temperature_min_c IS NULL OR temperature_max_c IS NULL OR "
            "temperature_min_c <= temperature_max_c",
            name="temperature_min_le_max",
        ),
        CheckConstraint(
            "humidity_min_percent IS NULL OR humidity_max_percent IS NULL OR "
            "humidity_min_percent <= humidity_max_percent",
            name="humidity_min_le_max",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    temperature_min_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    temperature_max_c: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity_min_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    humidity_max_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
