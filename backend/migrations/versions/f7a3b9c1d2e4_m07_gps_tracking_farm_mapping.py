"""M07 GPS tracking and farm mapping schema.

Revision ID: f7a3b9c1d2e4
Revises: e6f2c9a4b7d1
Create Date: 2026-12-25
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "f7a3b9c1d2e4"
down_revision: Union[str, None] = "e6f2c9a4b7d1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "farm_boundaries",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("farm_name", sa.String(length=120), nullable=False),
        sa.Column("utara_number", sa.String(length=64), nullable=True),
        sa.Column("boundary_json", sa.Text(), nullable=False),
        sa.Column("area_sqm", sa.Float(), nullable=True),
        sa.Column("area_acres", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="draft"),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_by_user_id", sa.Integer(), nullable=True),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["verified_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", name="uq_farm_boundaries_user"),
        sa.CheckConstraint("area_sqm IS NULL OR area_sqm > 0", name="area_positive"),
        sa.CheckConstraint("status IN ('draft','verified')", name="status_valid"),
    )
    op.create_index("ix_farm_boundaries_user_id", "farm_boundaries", ["user_id"])

    op.create_table(
        "farm_boundary_revisions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("farm_boundary_id", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("boundary_json", sa.Text(), nullable=False),
        sa.Column("area_sqm", sa.Float(), nullable=True),
        sa.Column("area_acres", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("changed_by_user_id", sa.Integer(), nullable=True),
        sa.Column("change_reason", sa.String(length=200), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["farm_boundary_id"], ["farm_boundaries.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["changed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("farm_boundary_id", "revision", name="uq_farm_boundary_revision"),
    )
    op.create_index("ix_farm_boundary_revisions_farm_boundary_id", "farm_boundary_revisions", ["farm_boundary_id"])

    op.create_table(
        "farm_zones",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("farm_boundary_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("zone_type", sa.String(length=40), nullable=True),
        sa.Column("crop", sa.String(length=80), nullable=True),
        sa.Column("boundary_json", sa.Text(), nullable=False),
        sa.Column("area_sqm", sa.Float(), nullable=True),
        sa.Column("area_acres", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["farm_boundary_id"], ["farm_boundaries.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("farm_boundary_id", "name", name="uq_farm_zone_name"),
        sa.CheckConstraint("area_sqm IS NULL OR area_sqm > 0", name="zone_area_positive"),
        sa.CheckConstraint("status IN ('active','inactive')", name="zone_status_valid"),
    )
    op.create_index("ix_farm_zones_farm_boundary_id", "farm_zones", ["farm_boundary_id"])

    op.create_table(
        "robot_locations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("message_id", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=16), nullable=False),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("accuracy_meters", sa.Float(), nullable=True),
        sa.Column("altitude_meters", sa.Float(), nullable=True),
        sa.Column("speed_mps", sa.Float(), nullable=True),
        sa.Column("heading_degrees", sa.Float(), nullable=True),
        sa.Column("fix_quality", sa.String(length=16), nullable=False, server_default="unknown"),
        sa.Column("device_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["robot_id"], ["robots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", "message_id", name="uq_robot_location_device_message"),
        sa.CheckConstraint("latitude >= -90 AND latitude <= 90", name="rl_lat_range"),
        sa.CheckConstraint("longitude >= -180 AND longitude <= 180", name="rl_lon_range"),
    )
    op.create_index("ix_robot_locations_robot_id", "robot_locations", ["robot_id"])
    op.create_index("ix_robot_locations_device_id", "robot_locations", ["device_id"])
    op.create_index("ix_robot_locations_robot_received", "robot_locations", ["robot_id", "received_at"])
    op.create_index("ix_robot_locations_received", "robot_locations", ["received_at"])

    op.create_table(
        "sensor_positions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("farm_boundary_id", sa.Integer(), nullable=True),
        sa.Column("farm_zone_id", sa.Integer(), nullable=True),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("accuracy_meters", sa.Float(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="draft"),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_boundary_id"], ["farm_boundaries.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["farm_zone_id"], ["farm_zones.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["verified_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", name="uq_sensor_positions_device"),
        sa.CheckConstraint("latitude >= -90 AND latitude <= 90", name="sp_lat_range"),
        sa.CheckConstraint("longitude >= -180 AND longitude <= 180", name="sp_lon_range"),
        sa.CheckConstraint("status IN ('draft','verified')", name="sp_status_valid"),
    )
    op.create_index("ix_sensor_positions_device_id", "sensor_positions", ["device_id"], unique=True)
    op.create_index("ix_sensor_positions_farm_boundary_id", "sensor_positions", ["farm_boundary_id"])
    op.create_index("ix_sensor_positions_farm_zone_id", "sensor_positions", ["farm_zone_id"])


def downgrade() -> None:
    op.drop_table("sensor_positions")
    op.drop_table("robot_locations")
    op.drop_table("farm_zones")
    op.drop_table("farm_boundary_revisions")
    op.drop_table("farm_boundaries")