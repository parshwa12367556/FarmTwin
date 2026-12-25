"""M05 environmental monitoring schema.

Revision ID: d5e1b8f3a2c4
Revises: c4d9a7e1f2b3
Create Date: 2026-12-25
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "d5e1b8f3a2c4"
down_revision: Union[str, None] = "c4d9a7e1f2b3"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "environment_readings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("message_id", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=16), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("temperature_c", sa.Float(), nullable=True),
        sa.Column("humidity_percent", sa.Float(), nullable=True),
        sa.Column("rain_status", sa.String(length=16), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "source IN ('measured','simulated')",
            name=op.f("ck_environment_readings_source_valid"),
        ),
        sa.CheckConstraint(
            "temperature_c IS NOT NULL OR humidity_percent IS NOT NULL "
            "OR rain_status IS NOT NULL",
            name=op.f("ck_environment_readings_at_least_one_value"),
        ),
        sa.CheckConstraint(
            "temperature_c IS NULL OR "
            "(temperature_c >= -40 AND temperature_c <= 80)",
            name=op.f("ck_environment_readings_temperature_range"),
        ),
        sa.CheckConstraint(
            "humidity_percent IS NULL OR "
            "(humidity_percent >= 0 AND humidity_percent <= 100)",
            name=op.f("ck_environment_readings_humidity_range"),
        ),
        sa.CheckConstraint(
            "rain_status IS NULL OR rain_status IN ('dry','rain')",
            name=op.f("ck_environment_readings_rain_status_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_environment_readings_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_environment_readings")),
        sa.UniqueConstraint(
            "device_id",
            "message_id",
            name="uq_environment_reading_device_message",
        ),
    )
    with op.batch_alter_table("environment_readings", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_environment_readings_device_id"),
            ["device_id"],
            unique=False,
        )
        batch_op.create_index(
            "ix_environment_readings_device_recorded",
            ["device_id", "recorded_at"],
            unique=False,
        )
        batch_op.create_index(
            "ix_environment_readings_device_received",
            ["device_id", "received_at"],
            unique=False,
        )
        batch_op.create_index(
            "ix_environment_readings_received",
            ["received_at"],
            unique=False,
        )

    op.create_table(
        "environment_thresholds",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("temperature_min_c", sa.Float(), nullable=True),
        sa.Column("temperature_max_c", sa.Float(), nullable=True),
        sa.Column("humidity_min_percent", sa.Float(), nullable=True),
        sa.Column("humidity_max_percent", sa.Float(), nullable=True),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "temperature_min_c IS NULL OR "
            "(temperature_min_c >= -40 AND temperature_min_c <= 80)",
            name=op.f("ck_environment_thresholds_temperature_min_range"),
        ),
        sa.CheckConstraint(
            "temperature_max_c IS NULL OR "
            "(temperature_max_c >= -40 AND temperature_max_c <= 80)",
            name=op.f("ck_environment_thresholds_temperature_max_range"),
        ),
        sa.CheckConstraint(
            "humidity_min_percent IS NULL OR "
            "(humidity_min_percent >= 0 AND humidity_min_percent <= 100)",
            name=op.f("ck_environment_thresholds_humidity_min_range"),
        ),
        sa.CheckConstraint(
            "humidity_max_percent IS NULL OR "
            "(humidity_max_percent >= 0 AND humidity_max_percent <= 100)",
            name=op.f("ck_environment_thresholds_humidity_max_range"),
        ),
        sa.CheckConstraint(
            "temperature_min_c IS NULL OR temperature_max_c IS NULL OR "
            "temperature_min_c <= temperature_max_c",
            name=op.f("ck_environment_thresholds_temperature_min_le_max"),
        ),
        sa.CheckConstraint(
            "humidity_min_percent IS NULL OR humidity_max_percent IS NULL OR "
            "humidity_min_percent <= humidity_max_percent",
            name=op.f("ck_environment_thresholds_humidity_min_le_max"),
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_environment_thresholds_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["updated_by_user_id"],
            ["users.id"],
            name=op.f("fk_environment_thresholds_updated_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_environment_thresholds")),
        sa.UniqueConstraint(
            "device_id", name="uq_environment_thresholds_device_id"
        ),
    )


def downgrade() -> None:
    op.drop_table("environment_thresholds")
    op.drop_table("environment_readings")
