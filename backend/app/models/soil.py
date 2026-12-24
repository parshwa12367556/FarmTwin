"""Soil telemetry, calibration, threshold and crop profile models (M04).

M04 stores soil moisture and pH readings only from authenticated devices
(FR-M04-01), keeps raw values and calibrated values with the calibration
reference and date (FR-M04-03, NFR-DATA-05), and stores configurable
thresholds per device and per approved crop profile (FR-M04-04).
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
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, utcnow

SOIL_SCHEMA_VERSION = "1"
SOIL_SOURCES = ("measured", "simulated")
SOIL_FRESHNESS_STATUSES = ("fresh", "stale", "no_data", "disabled")

# Approved seven crops (FT-DOC-01, BAS-04). Thresholds start unset and are
# configured through the M04 API; no agronomic value is invented here.
CROP_PROFILES: tuple[tuple[str, str], ...] = (
    ("CR-SC", "Sugarcane"),
    ("CR-PD", "Paddy (Rice)"),
    ("CR-GN", "Groundnut"),
    ("CR-TU", "Turmeric"),
    ("CR-CH", "Chilli"),
    ("CR-JW", "Jowar"),
    ("CR-TB", "Tobacco"),
)


class SoilReading(Base):
    __tablename__ = "soil_readings"
    __table_args__ = (
        UniqueConstraint(
            "device_id",
            "message_id",
            name="uq_soil_reading_device_message",
        ),
        CheckConstraint(
            "source IN ('measured','simulated')",
            name="source_valid",
        ),
        CheckConstraint(
            "soil_moisture_raw IS NOT NULL OR soil_ph_raw IS NOT NULL",
            name="at_least_one_value",
        ),
        CheckConstraint(
            "soil_moisture_raw IS NULL OR (soil_moisture_raw >= 0 AND soil_moisture_raw <= 100)",
            name="moisture_raw_range",
        ),
        CheckConstraint(
            "soil_ph_raw IS NULL OR (soil_ph_raw >= 0 AND soil_ph_raw <= 14)",
            name="ph_raw_range",
        ),
        CheckConstraint(
            "soil_moisture_calibrated IS NULL OR "
            "(soil_moisture_calibrated >= 0 AND soil_moisture_calibrated <= 100)",
            name="moisture_calibrated_range",
        ),
        CheckConstraint(
            "soil_ph_calibrated IS NULL OR "
            "(soil_ph_calibrated >= 0 AND soil_ph_calibrated <= 14)",
            name="ph_calibrated_range",
        ),
        Index("ix_soil_readings_device_recorded", "device_id", "recorded_at"),
        Index("ix_soil_readings_device_received", "device_id", "received_at"),
        Index("ix_soil_readings_received", "received_at"),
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
    soil_moisture_raw: Mapped[float | None] = mapped_column(Float, nullable=True)
    soil_ph_raw: Mapped[float | None] = mapped_column(Float, nullable=True)
    soil_moisture_calibrated: Mapped[float | None] = mapped_column(
        Float, nullable=True
    )
    soil_ph_calibrated: Mapped[float | None] = mapped_column(Float, nullable=True)
    calibration_id: Mapped[int | None] = mapped_column(
        ForeignKey("soil_calibrations.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    calibration: Mapped["SoilCalibration | None"] = relationship(lazy="selectin")


class SoilCalibration(Base):
    __tablename__ = "soil_calibrations"
    __table_args__ = (
        CheckConstraint("moisture_slope > 0", name="moisture_slope_positive"),
        CheckConstraint("ph_slope > 0", name="ph_slope_positive"),
        Index("ix_soil_calibrations_device_calibrated", "device_id", "calibrated_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True
    )
    moisture_slope: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    moisture_offset: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    ph_slope: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    ph_offset: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    calibrated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )


class SoilThreshold(TimestampMixin, Base):
    __tablename__ = "soil_thresholds"
    __table_args__ = (
        CheckConstraint(
            "moisture_min_percent IS NULL OR "
            "(moisture_min_percent >= 0 AND moisture_min_percent <= 100)",
            name="moisture_min_range",
        ),
        CheckConstraint(
            "moisture_max_percent IS NULL OR "
            "(moisture_max_percent >= 0 AND moisture_max_percent <= 100)",
            name="moisture_max_range",
        ),
        CheckConstraint(
            "ph_min IS NULL OR (ph_min >= 0 AND ph_min <= 14)",
            name="ph_min_range",
        ),
        CheckConstraint(
            "ph_max IS NULL OR (ph_max >= 0 AND ph_max <= 14)",
            name="ph_max_range",
        ),
        CheckConstraint(
            "moisture_min_percent IS NULL OR moisture_max_percent IS NULL OR "
            "moisture_min_percent <= moisture_max_percent",
            name="moisture_min_le_max",
        ),
        CheckConstraint(
            "ph_min IS NULL OR ph_max IS NULL OR ph_min <= ph_max",
            name="ph_min_le_max",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(
        ForeignKey("devices.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    moisture_min_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    moisture_max_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    ph_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    ph_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )


class CropSoilProfile(TimestampMixin, Base):
    __tablename__ = "soil_crop_profiles"
    __table_args__ = (
        CheckConstraint(
            "moisture_min_percent IS NULL OR "
            "(moisture_min_percent >= 0 AND moisture_min_percent <= 100)",
            name="moisture_min_range",
        ),
        CheckConstraint(
            "moisture_max_percent IS NULL OR "
            "(moisture_max_percent >= 0 AND moisture_max_percent <= 100)",
            name="moisture_max_range",
        ),
        CheckConstraint(
            "ph_min IS NULL OR (ph_min >= 0 AND ph_min <= 14)",
            name="ph_min_range",
        ),
        CheckConstraint(
            "ph_max IS NULL OR (ph_max >= 0 AND ph_max <= 14)",
            name="ph_max_range",
        ),
        CheckConstraint(
            "moisture_min_percent IS NULL OR moisture_max_percent IS NULL OR "
            "moisture_min_percent <= moisture_max_percent",
            name="moisture_min_le_max",
        ),
        CheckConstraint(
            "ph_min IS NULL OR ph_max IS NULL OR ph_min <= ph_max",
            name="ph_min_le_max",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    crop_code: Mapped[str] = mapped_column(
        String(16), unique=True, nullable=False, index=True
    )
    crop_name: Mapped[str] = mapped_column(String(64), nullable=False)
    moisture_min_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    moisture_max_percent: Mapped[float | None] = mapped_column(Float, nullable=True)
    ph_min: Mapped[float | None] = mapped_column(Float, nullable=True)
    ph_max: Mapped[float | None] = mapped_column(Float, nullable=True)
    updated_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
