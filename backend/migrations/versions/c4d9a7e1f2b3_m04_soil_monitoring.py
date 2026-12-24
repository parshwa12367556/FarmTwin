"""M04 soil monitoring schema.

Revision ID: c4d9a7e1f2b3
Revises: b8e4f1c2a9d7
Create Date: 2026-12-24
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "c4d9a7e1f2b3"
down_revision: Union[str, None] = "b8e4f1c2a9d7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CROP_PROFILES = (
    ("CR-SC", "Sugarcane"),
    ("CR-PD", "Paddy (Rice)"),
    ("CR-GN", "Groundnut"),
    ("CR-TU", "Turmeric"),
    ("CR-CH", "Chilli"),
    ("CR-JW", "Jowar"),
    ("CR-TB", "Tobacco"),
)


def upgrade() -> None:
    op.create_table(
        "soil_calibrations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("moisture_slope", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("moisture_offset", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("ph_slope", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("ph_offset", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("calibrated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "moisture_slope > 0",
            name=op.f("ck_soil_calibrations_moisture_slope_positive"),
        ),
        sa.CheckConstraint(
            "ph_slope > 0",
            name=op.f("ck_soil_calibrations_ph_slope_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_soil_calibrations_created_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_soil_calibrations_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_soil_calibrations")),
    )
    with op.batch_alter_table("soil_calibrations", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_soil_calibrations_device_id"), ["device_id"], unique=False
        )
        batch_op.create_index(
            "ix_soil_calibrations_device_calibrated",
            ["device_id", "calibrated_at"],
            unique=False,
        )

    op.create_table(
        "soil_readings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("message_id", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=16), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("soil_moisture_raw", sa.Float(), nullable=True),
        sa.Column("soil_ph_raw", sa.Float(), nullable=True),
        sa.Column("soil_moisture_calibrated", sa.Float(), nullable=True),
        sa.Column("soil_ph_calibrated", sa.Float(), nullable=True),
        sa.Column("calibration_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "source IN ('measured','simulated')",
            name=op.f("ck_soil_readings_source_valid"),
        ),
        sa.CheckConstraint(
            "soil_moisture_raw IS NOT NULL OR soil_ph_raw IS NOT NULL",
            name=op.f("ck_soil_readings_at_least_one_value"),
        ),
        sa.CheckConstraint(
            "soil_moisture_raw IS NULL OR "
            "(soil_moisture_raw >= 0 AND soil_moisture_raw <= 100)",
            name=op.f("ck_soil_readings_moisture_raw_range"),
        ),
        sa.CheckConstraint(
            "soil_ph_raw IS NULL OR (soil_ph_raw >= 0 AND soil_ph_raw <= 14)",
            name=op.f("ck_soil_readings_ph_raw_range"),
        ),
        sa.CheckConstraint(
            "soil_moisture_calibrated IS NULL OR "
            "(soil_moisture_calibrated >= 0 AND soil_moisture_calibrated <= 100)",
            name=op.f("ck_soil_readings_moisture_calibrated_range"),
        ),
        sa.CheckConstraint(
            "soil_ph_calibrated IS NULL OR "
            "(soil_ph_calibrated >= 0 AND soil_ph_calibrated <= 14)",
            name=op.f("ck_soil_readings_ph_calibrated_range"),
        ),
        sa.ForeignKeyConstraint(
            ["calibration_id"],
            ["soil_calibrations.id"],
            name=op.f("fk_soil_readings_calibration_id_soil_calibrations"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_soil_readings_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_soil_readings")),
        sa.UniqueConstraint(
            "device_id",
            "message_id",
            name="uq_soil_reading_device_message",
        ),
    )
    with op.batch_alter_table("soil_readings", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_soil_readings_device_id"), ["device_id"], unique=False
        )
        batch_op.create_index(
            "ix_soil_readings_device_recorded",
            ["device_id", "recorded_at"],
            unique=False,
        )
        batch_op.create_index(
            "ix_soil_readings_device_received",
            ["device_id", "received_at"],
            unique=False,
        )
        batch_op.create_index(
            "ix_soil_readings_received", ["received_at"], unique=False
        )

    op.create_table(
        "soil_thresholds",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("moisture_min_percent", sa.Float(), nullable=True),
        sa.Column("moisture_max_percent", sa.Float(), nullable=True),
        sa.Column("ph_min", sa.Float(), nullable=True),
        sa.Column("ph_max", sa.Float(), nullable=True),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "moisture_min_percent IS NULL OR "
            "(moisture_min_percent >= 0 AND moisture_min_percent <= 100)",
            name=op.f("ck_soil_thresholds_moisture_min_range"),
        ),
        sa.CheckConstraint(
            "moisture_max_percent IS NULL OR "
            "(moisture_max_percent >= 0 AND moisture_max_percent <= 100)",
            name=op.f("ck_soil_thresholds_moisture_max_range"),
        ),
        sa.CheckConstraint(
            "ph_min IS NULL OR (ph_min >= 0 AND ph_min <= 14)",
            name=op.f("ck_soil_thresholds_ph_min_range"),
        ),
        sa.CheckConstraint(
            "ph_max IS NULL OR (ph_max >= 0 AND ph_max <= 14)",
            name=op.f("ck_soil_thresholds_ph_max_range"),
        ),
        sa.CheckConstraint(
            "moisture_min_percent IS NULL OR moisture_max_percent IS NULL OR "
            "moisture_min_percent <= moisture_max_percent",
            name=op.f("ck_soil_thresholds_moisture_min_le_max"),
        ),
        sa.CheckConstraint(
            "ph_min IS NULL OR ph_max IS NULL OR ph_min <= ph_max",
            name=op.f("ck_soil_thresholds_ph_min_le_max"),
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_soil_thresholds_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_user_id"],
            ["users.id"],
            name=op.f("fk_soil_thresholds_updated_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_soil_thresholds")),
        sa.UniqueConstraint("device_id", name="uq_soil_thresholds_device_id"),
    )

    op.create_table(
        "soil_crop_profiles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("crop_code", sa.String(length=16), nullable=False),
        sa.Column("crop_name", sa.String(length=64), nullable=False),
        sa.Column("moisture_min_percent", sa.Float(), nullable=True),
        sa.Column("moisture_max_percent", sa.Float(), nullable=True),
        sa.Column("ph_min", sa.Float(), nullable=True),
        sa.Column("ph_max", sa.Float(), nullable=True),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "moisture_min_percent IS NULL OR "
            "(moisture_min_percent >= 0 AND moisture_min_percent <= 100)",
            name=op.f("ck_soil_crop_profiles_moisture_min_range"),
        ),
        sa.CheckConstraint(
            "moisture_max_percent IS NULL OR "
            "(moisture_max_percent >= 0 AND moisture_max_percent <= 100)",
            name=op.f("ck_soil_crop_profiles_moisture_max_range"),
        ),
        sa.CheckConstraint(
            "ph_min IS NULL OR (ph_min >= 0 AND ph_min <= 14)",
            name=op.f("ck_soil_crop_profiles_ph_min_range"),
        ),
        sa.CheckConstraint(
            "ph_max IS NULL OR (ph_max >= 0 AND ph_max <= 14)",
            name=op.f("ck_soil_crop_profiles_ph_max_range"),
        ),
        sa.CheckConstraint(
            "moisture_min_percent IS NULL OR moisture_max_percent IS NULL OR "
            "moisture_min_percent <= moisture_max_percent",
            name=op.f("ck_soil_crop_profiles_moisture_min_le_max"),
        ),
        sa.CheckConstraint(
            "ph_min IS NULL OR ph_max IS NULL OR ph_min <= ph_max",
            name=op.f("ck_soil_crop_profiles_ph_min_le_max"),
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_user_id"],
            ["users.id"],
            name=op.f("fk_soil_crop_profiles_updated_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_soil_crop_profiles")),
    )
    with op.batch_alter_table("soil_crop_profiles", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_soil_crop_profiles_crop_code"),
            ["crop_code"],
            unique=True,
        )

    crop_table = sa.table(
        "soil_crop_profiles",
        sa.column("crop_code", sa.String(length=16)),
        sa.column("crop_name", sa.String(length=64)),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    op.bulk_insert(
        crop_table,
        [
            {
                "crop_code": code,
                "crop_name": name,
                "created_at": now,
                "updated_at": now,
            }
            for code, name in CROP_PROFILES
        ],
    )


def downgrade() -> None:
    op.drop_table("soil_crop_profiles")
    op.drop_table("soil_thresholds")
    op.drop_table("soil_readings")
    op.drop_table("soil_calibrations")
