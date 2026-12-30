"""Robot and robot-user assignment models (M02)."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, utcnow

ROBOT_STATUSES = ("active", "inactive")
ROBOT_OPERATIONAL_STATUSES = ("idle", "operating", "maintenance", "fault")


class Robot(TimestampMixin, Base):
    __tablename__ = "robots"
    __table_args__ = (
        CheckConstraint(
            "status IN ('active','inactive')",
            name="status_valid",
        ),
        CheckConstraint(
            "operational_status IN ('idle','operating','maintenance','fault')",
            name="operational_status_valid",
        ),
        Index("ix_robots_status", "status"),
        Index("ix_robots_operational_status", "operational_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    robot_uid: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
    status: Mapped[str] = mapped_column(
        String(20), default="active", nullable=False
    )
    operational_status: Mapped[str] = mapped_column(
        String(20), default="idle", nullable=False
    )
    created_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    user_assignments: Mapped[list["RobotUserAssignment"]] = relationship(
        back_populates="robot", cascade="all, delete-orphan", lazy="selectin"
    )
    device_associations: Mapped[list["RobotDeviceAssociation"]] = relationship(
        back_populates="robot", lazy="selectin"
    )

    @property
    def is_active(self) -> bool:
        return self.status == "active"


class RobotUserAssignment(Base):
    __tablename__ = "robot_user_assignments"
    __table_args__ = (
        Index(
            "uq_robot_user_assignments_active",
            "robot_id",
            "user_id",
            unique=True,
            sqlite_where=text("removed_at IS NULL"),
            postgresql_where=text("removed_at IS NULL"),
        ),
        Index(
            "ix_robot_user_assignments_user_active",
            "user_id",
            "removed_at",
        ),
        Index(
            "ix_robot_user_assignments_robot",
            "robot_id",
            "removed_at",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    robot_id: Mapped[int] = mapped_column(
        ForeignKey("robots.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )
    removed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    robot: Mapped["Robot"] = relationship(back_populates="user_assignments")


from app.models.device import RobotDeviceAssociation  # noqa: E402
