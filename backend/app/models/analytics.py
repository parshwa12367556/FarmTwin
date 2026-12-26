"""M14 Analytics/Retention, M15 Reports/Export, and M16 Settings models."""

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

from app.database.base import Base, TimestampMixin, utcnow


class TelemetryAggregate(Base):
    __tablename__ = "telemetry_aggregates"
    __table_args__ = (
        UniqueConstraint(
            "bucket_type",
            "metric_group",
            "device_id",
            "bucket_start",
            name="uq_telemetry_agg_bucket",
        ),
        CheckConstraint("bucket_type IN ('hourly','daily')", name="agg_bucket_type_valid"),
        CheckConstraint(
            "metric_group IN ('soil','environment','water','power','location')",
            name="agg_metric_group_valid",
        ),
        CheckConstraint("sample_count >= 0", name="agg_sample_count_nonneg"),
        CheckConstraint("source IN ('measured','simulated','mixed')", name="agg_source_valid"),
        Index("ix_telemetry_agg_group_start", "metric_group", "bucket_start"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    bucket_type: Mapped[str] = mapped_column(String(12), nullable=False)
    metric_group: Mapped[str] = mapped_column(String(20), nullable=False)
    device_id: Mapped[int] = mapped_column(ForeignKey("devices.id", ondelete="CASCADE"), nullable=False, index=True)
    bucket_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    metrics_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    source: Mapped[str] = mapped_column(String(12), nullable=False, default="measured")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class RetentionPolicy(TimestampMixin, Base):
    __tablename__ = "retention_policies"
    __table_args__ = (
        UniqueConstraint("table_name", name="uq_retention_policy_table"),
        CheckConstraint("retention_days >= 1", name="ret_policy_days_pos"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    table_name: Mapped[str] = mapped_column(String(64), nullable=False)
    retention_days: Mapped[int] = mapped_column(Integer, nullable=False)
    archive_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # Disabled by default per NFR-DATA-03: no automatic deletion without export/confirmation.
    auto_delete_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    last_pruned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class ReportJob(Base):
    __tablename__ = "report_jobs"
    __table_args__ = (
        UniqueConstraint("report_uid", name="uq_report_jobs_uid"),
        CheckConstraint("format IN ('csv','json','pdf')", name="report_format_valid"),
        CheckConstraint("status IN ('pending','running','completed','failed')", name="report_status_valid"),
        CheckConstraint("row_count IS NULL OR row_count >= 0", name="report_row_count_nonneg"),
        Index("ix_report_jobs_user_created", "requested_by_user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_uid: Mapped[str] = mapped_column(String(48), nullable=False)
    requested_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    report_type: Mapped[str] = mapped_column(String(48), nullable=False)
    format: Mapped[str] = mapped_column(String(12), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    filter_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    file_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    row_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SystemSetting(TimestampMixin, Base):
    __tablename__ = "system_settings"
    __table_args__ = (UniqueConstraint("key", name="uq_system_settings_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    key: Mapped[str] = mapped_column(String(80), nullable=False)
    value_json: Mapped[str] = mapped_column(Text, nullable=False, default="null")
    category: Mapped[str] = mapped_column(String(40), nullable=False, default="general")
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    updated_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class UserSetting(TimestampMixin, Base):
    __tablename__ = "user_settings"
    __table_args__ = (UniqueConstraint("user_id", "key", name="uq_user_settings_user_key"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    key: Mapped[str] = mapped_column(String(80), nullable=False)
    value_json: Mapped[str] = mapped_column(Text, nullable=False, default="null")
