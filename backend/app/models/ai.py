"""M19–M22 AI module metadata models (files stay in protected folders)."""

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
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, utcnow


class AiModelRegistry(TimestampMixin, Base):
    __tablename__ = "ai_model_registry"
    __table_args__ = (
        UniqueConstraint("model_name", "model_version", name="uq_ai_model_name_ver"),
        CheckConstraint(
            "task_type IN ('crop_disease','pest_risk','nutrient_deficiency','advisory')",
            name="ai_model_task_valid",
        ),
        CheckConstraint(
            "status IN ('draft','active','deprecated','disabled')",
            name="ai_model_status_valid",
        ),
        CheckConstraint(
            "confidence_threshold >= 0 AND confidence_threshold <= 1",
            name="ai_model_conf_thr_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    task_type: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    artifact_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    artifact_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence_threshold: Mapped[float] = mapped_column(Float, nullable=False, default=0.7)
    metadata_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    registered_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)


class AiUploadedImage(Base):
    __tablename__ = "ai_uploaded_images"
    __table_args__ = (
        UniqueConstraint("image_uid", name="uq_ai_uploaded_images_uid"),
        CheckConstraint("size_bytes > 0", name="ai_image_size_pos"),
        CheckConstraint("status IN ('stored','quarantined','deleted')", name="ai_image_status_valid"),
        Index("ix_ai_images_user_created", "uploaded_by_user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    image_uid: Mapped[str] = mapped_column(String(48), nullable=False)
    uploaded_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    farm_zone_id: Mapped[int | None] = mapped_column(ForeignKey("farm_zones.id", ondelete="SET NULL"), nullable=True)
    robot_id: Mapped[int | None] = mapped_column(ForeignKey("robots.id", ondelete="SET NULL"), nullable=True)
    device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="stored")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AiInferenceResult(Base):
    __tablename__ = "ai_inference_results"
    __table_args__ = (
        UniqueConstraint("result_uid", name="uq_ai_inference_results_uid"),
        CheckConstraint(
            "task_type IN ('crop_disease','pest_risk','nutrient_deficiency','advisory')",
            name="ai_result_task_valid",
        ),
        CheckConstraint("confidence >= 0 AND confidence <= 1", name="ai_result_conf_range"),
        CheckConstraint(
            "risk_level IS NULL OR risk_level IN ('low','medium','high','critical','unknown')",
            name="ai_result_risk_valid",
        ),
        CheckConstraint(
            "latency_ms IS NULL OR latency_ms >= 0",
            name="ai_result_latency_nonneg",
        ),
        CheckConstraint(
            "status IN ('completed','abstained','failed')",
            name="ai_result_status_valid",
        ),
        Index("ix_ai_results_task_created", "task_type", "created_at"),
        Index("ix_ai_results_device_created", "device_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    result_uid: Mapped[str] = mapped_column(String(48), nullable=False)
    task_type: Mapped[str] = mapped_column(String(24), nullable=False)
    model_id: Mapped[int | None] = mapped_column(ForeignKey("ai_model_registry.id", ondelete="SET NULL"), nullable=True)
    model_name: Mapped[str] = mapped_column(String(80), nullable=False)
    model_version: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    abstain: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    image_id: Mapped[int | None] = mapped_column(ForeignKey("ai_uploaded_images.id", ondelete="SET NULL"), nullable=True)
    device_id: Mapped[int | None] = mapped_column(ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    farm_zone_id: Mapped[int | None] = mapped_column(ForeignKey("farm_zones.id", ondelete="SET NULL"), nullable=True)
    requested_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    prediction_label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    risk_level: Mapped[str | None] = mapped_column(String(16), nullable=True)
    result_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="completed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class AiAdvisory(TimestampMixin, Base):
    __tablename__ = "ai_advisories"
    __table_args__ = (
        UniqueConstraint("advisory_uid", name="uq_ai_advisories_uid"),
        CheckConstraint(
            "category IN ('disease','pest','nutrient','irrigation','general')",
            name="ai_advisory_cat_valid",
        ),
        CheckConstraint(
            "status IN ('draft','active','acknowledged','dismissed')",
            name="ai_advisory_status_valid",
        ),
        Index("ix_ai_advisories_zone_status", "farm_zone_id", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    advisory_uid: Mapped[str] = mapped_column(String(48), nullable=False)
    inference_result_id: Mapped[int | None] = mapped_column(ForeignKey("ai_inference_results.id", ondelete="SET NULL"), nullable=True)
    farm_zone_id: Mapped[int | None] = mapped_column(ForeignKey("farm_zones.id", ondelete="SET NULL"), nullable=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    recommendation_text: Mapped[str] = mapped_column(Text, nullable=False)
    safety_notice: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    reviewed_by_user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
