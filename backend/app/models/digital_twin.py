"""M11 Real-Time Digital Twin models."""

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
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, utcnow


class DigitalTwinState(TimestampMixin, Base):
    __tablename__ = "digital_twin_states"
    __table_args__ = (
        UniqueConstraint("robot_id", name="uq_digital_twin_state_robot"),
        CheckConstraint(
            "sync_status IN ('synced','stale','offline','no_data')",
            name="twin_sync_status_valid",
        ),
        CheckConstraint(
            "source IN ('measured','simulated','derived')",
            name="twin_source_valid",
        ),
        CheckConstraint("revision >= 1", name="twin_revision_pos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    robot_id: Mapped[int] = mapped_column(ForeignKey("robots.id", ondelete="CASCADE"), nullable=False, index=True)
    farm_boundary_id: Mapped[int | None] = mapped_column(ForeignKey("farm_boundaries.id", ondelete="SET NULL"), nullable=True, index=True)
    operational_mode: Mapped[str] = mapped_column(String(32), nullable=False, default="idle")
    sync_status: Mapped[str] = mapped_column(String(16), nullable=False, default="no_data")
    source: Mapped[str] = mapped_column(String(16), nullable=False, default="derived")
    state_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class DigitalTwinSnapshot(Base):
    __tablename__ = "digital_twin_snapshots"
    __table_args__ = (
        UniqueConstraint("robot_id", "revision", name="uq_digital_twin_snapshot_rev"),
        CheckConstraint(
            "sync_status IN ('synced','stale','offline','no_data')",
            name="twin_snap_sync_status_valid",
        ),
        Index("ix_digital_twin_snapshots_robot_captured", "robot_id", "captured_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    robot_id: Mapped[int] = mapped_column(ForeignKey("robots.id", ondelete="CASCADE"), nullable=False, index=True)
    revision: Mapped[int] = mapped_column(Integer, nullable=False)
    sync_status: Mapped[str] = mapped_column(String(16), nullable=False)
    state_json: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    captured_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
