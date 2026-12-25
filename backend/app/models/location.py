"""M07 GPS tracking and farm mapping models."""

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
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, utcnow

GPS_SCHEMA_VERSION = "1"


class FarmBoundary(TimestampMixin, Base):
    __tablename__ = "farm_boundaries"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_farm_boundaries_user"),
        CheckConstraint("area_sqm IS NULL OR area_sqm > 0", name="area_positive"),
        CheckConstraint("status IN ('draft','verified')", name="status_valid"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_name: Mapped[str] = mapped_column(String(120), nullable=False)
    utara_number: Mapped[str | None] = mapped_column(String(64), nullable=True)
    boundary_json: Mapped[str] = mapped_column(Text, nullable=False)
    area_sqm: Mapped[float | None] = mapped_column(Float, nullable=True)
    area_acres: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class FarmBoundaryRevision(Base):
    __tablename__ = "farm_boundary_revisions"
    __table_args__ = (
        UniqueConstraint("farm_boundary_id", "revision", name="uq_farm_boundary_revision"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    farm_boundary_id: Mapped[int] = mapped_column(ForeignKey("farm_boundaries.id", ondelete="CASCADE"), nullable=False, index=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    boundary_json: Mapped[str] = mapped_column(Text, nullable=False)
    area_sqm: Mapped[float | None] = mapped_column(Float, nullable=True)
    area_acres: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    changed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    change_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class FarmZone(TimestampMixin, Base):
    __tablename__ = "farm_zones"
    __table_args__ = (
        UniqueConstraint("farm_boundary_id", "name", name="uq_farm_zone_name"),
        CheckConstraint("area_sqm IS NULL OR area_sqm > 0", name="zone_area_positive"),
        CheckConstraint("status IN ('active','inactive')", name="zone_status_valid"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    farm_boundary_id: Mapped[int] = mapped_column(ForeignKey("farm_boundaries.id", ondelete="CASCADE"), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    zone_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    crop: Mapped[str | None] = mapped_column(String(80), nullable=True)
    boundary_json: Mapped[str] = mapped_column(Text, nullable=False)
    area_sqm: Mapped[float | None] = mapped_column(Float, nullable=True)
    area_acres: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="active")


class RobotLocation(Base):
    __tablename__ = "robot_locations"
    __table_args__ = (
        UniqueConstraint("device_id", "message_id", name="uq_robot_location_device_message"),
        CheckConstraint("latitude >= -90 AND latitude <= 90", name="rl_lat_range"),
        CheckConstraint("longitude >= -180 AND longitude <= 180", name="rl_lon_range"),
        Index("ix_robot_locations_robot_received", "robot_id", "received_at"),
        Index("ix_robot_locations_received", "received_at"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    robot_id: Mapped[int] = mapped_column(ForeignKey("robots.id", ondelete="CASCADE"), nullable=False, index=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    message_id: Mapped[str] = mapped_column(String(64), nullable=False)
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    accuracy_meters: Mapped[float | None] = mapped_column(Float, nullable=True)
    altitude_meters: Mapped[float | None] = mapped_column(Float, nullable=True)
    speed_mps: Mapped[float | None] = mapped_column(Float, nullable=True)
    heading_degrees: Mapped[float | None] = mapped_column(Float, nullable=True)
    fix_quality: Mapped[str] = mapped_column(String(16), nullable=False, default="unknown")
    device_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class SensorPosition(TimestampMixin, Base):
    __tablename__ = "sensor_positions"
    __table_args__ = (
        UniqueConstraint("device_id", name="uq_sensor_positions_device"),
        CheckConstraint("latitude >= -90 AND latitude <= 90", name="sp_lat_range"),
        CheckConstraint("longitude >= -180 AND longitude <= 180", name="sp_lon_range"),
        CheckConstraint("status IN ('draft','verified')", name="sp_status_valid"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    farm_boundary_id: Mapped[int | None] = mapped_column(ForeignKey("farm_boundaries.id", ondelete="SET NULL"), nullable=True, index=True)
    farm_zone_id: Mapped[int | None] = mapped_column(ForeignKey("farm_zones.id", ondelete="SET NULL"), nullable=True, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    accuracy_meters: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
PYEOF
echo done