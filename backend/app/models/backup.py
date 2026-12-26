"""Database backup and restore audit records (SEC-358, DBR-07, DBR-10)."""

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
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, utcnow


class BackupRecord(Base):
    __tablename__ = "backup_records"
    __table_args__ = (
        UniqueConstraint("backup_uid", name="uq_backup_records_uid"),
        CheckConstraint("size_bytes >= 0", name="backup_size_nonneg"),
        CheckConstraint(
            "backup_type IN ('manual','pre_migration','scheduled','pre_restore')",
            name="backup_type_valid",
        ),
        CheckConstraint(
            "status IN ('created','verified','restored','failed','pruned')",
            name="backup_status_valid",
        ),
        Index("ix_backup_records_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    backup_uid: Mapped[str] = mapped_column(String(48), nullable=False)
    filename: Mapped[str] = mapped_column(String(200), nullable=False)
    file_path: Mapped[str] = mapped_column(String(500), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    alembic_revision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    integrity_check_result: Mapped[str] = mapped_column(String(64), nullable=False)
    foreign_key_check_ok: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    backup_type: Mapped[str] = mapped_column(String(20), nullable=False, default="manual")
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="created")
    table_counts_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    created_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    restored_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
