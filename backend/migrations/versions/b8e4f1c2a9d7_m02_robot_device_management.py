"""M02 robot and device management schema.

Revision ID: b8e4f1c2a9d7
Revises: ef0620edcd78
Create Date: 2026-12-23
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "b8e4f1c2a9d7"
down_revision: Union[str, None] = "ef0620edcd78"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "robots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("robot_uid", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=True),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column(
            "operational_status",
            sa.String(length=20),
            nullable=False,
            server_default="idle",
        ),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('active','inactive')",
            name=op.f("ck_robots_status_valid"),
        ),
        sa.CheckConstraint(
            "operational_status IN ('idle','operating','maintenance','fault')",
            name=op.f("ck_robots_operational_status_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_robots_created_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_robots")),
    )
    with op.batch_alter_table("robots", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_robots_robot_uid"), ["robot_uid"], unique=True
        )
        batch_op.create_index("ix_robots_status", ["status"], unique=False)
        batch_op.create_index(
            "ix_robots_operational_status", ["operational_status"], unique=False
        )

    op.create_table(
        "devices",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column(
            "device_type", sa.String(length=20), nullable=False, server_default="rover"
        ),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("firmware_version", sa.String(length=50), nullable=True),
        sa.Column("configuration_json", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="active"),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_ip", sa.String(length=64), nullable=True),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('active','inactive')",
            name=op.f("ck_devices_status_valid"),
        ),
        sa.CheckConstraint(
            "device_type IN ('rover','simulator')",
            name=op.f("ck_devices_device_type_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_devices_created_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_devices")),
    )
    with op.batch_alter_table("devices", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_devices_device_id"), ["device_id"], unique=True
        )
        batch_op.create_index("ix_devices_status", ["status"], unique=False)
        batch_op.create_index("ix_devices_type", ["device_type"], unique=False)
        batch_op.create_index("ix_devices_last_seen", ["last_seen_at"], unique=False)

    op.create_table(
        "robot_user_assignments",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("assigned_by_user_id", sa.Integer(), nullable=True),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["assigned_by_user_id"],
            ["users.id"],
            name=op.f("fk_robot_user_assignments_assigned_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["robot_id"],
            ["robots.id"],
            name=op.f("fk_robot_user_assignments_robot_id_robots"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_robot_user_assignments_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_robot_user_assignments")),
    )
    with op.batch_alter_table("robot_user_assignments", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_robot_user_assignments_robot_id"), ["robot_id"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_robot_user_assignments_user_id"), ["user_id"], unique=False
        )
        batch_op.create_index(
            "uq_robot_user_assignments_active",
            ["robot_id", "user_id"],
            unique=True,
            sqlite_where=sa.text("removed_at IS NULL"),
            postgresql_where=sa.text("removed_at IS NULL"),
        )
        batch_op.create_index(
            "ix_robot_user_assignments_user_active",
            ["user_id", "removed_at"],
            unique=False,
        )
        batch_op.create_index(
            "ix_robot_user_assignments_robot",
            ["robot_id", "removed_at"],
            unique=False,
        )

    op.create_table(
        "robot_device_associations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("assigned_by_user_id", sa.Integer(), nullable=True),
        sa.Column("assigned_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("released_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("release_reason", sa.String(length=100), nullable=True),
        sa.ForeignKeyConstraint(
            ["assigned_by_user_id"],
            ["users.id"],
            name=op.f("fk_robot_device_associations_assigned_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_robot_device_associations_device_id_devices"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["robot_id"],
            ["robots.id"],
            name=op.f("fk_robot_device_associations_robot_id_robots"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_robot_device_associations")),
    )
    with op.batch_alter_table("robot_device_associations", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_robot_device_associations_robot_id"),
            ["robot_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_robot_device_associations_device_id"),
            ["device_id"],
            unique=False,
        )
        batch_op.create_index(
            "uq_robot_device_assoc_active_device",
            ["device_id"],
            unique=True,
            sqlite_where=sa.text("released_at IS NULL"),
            postgresql_where=sa.text("released_at IS NULL"),
        )
        batch_op.create_index(
            "ix_robot_device_assoc_robot",
            ["robot_id", "assigned_at"],
            unique=False,
        )
        batch_op.create_index(
            "ix_robot_device_assoc_device",
            ["device_id", "assigned_at"],
            unique=False,
        )

    op.create_table(
        "device_credentials",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("secret_hash", sa.String(length=64), nullable=False),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_reason", sa.String(length=100), nullable=True),
        sa.Column("revoked_by_user_id", sa.Integer(), nullable=True),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["users.id"],
            name=op.f("fk_device_credentials_created_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_device_credentials_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["revoked_by_user_id"],
            ["users.id"],
            name=op.f("fk_device_credentials_revoked_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_device_credentials")),
        sa.UniqueConstraint(
            "secret_hash", name=op.f("uq_device_credentials_secret_hash")
        ),
    )
    with op.batch_alter_table("device_credentials", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_device_credentials_device_id"), ["device_id"], unique=False
        )
        batch_op.create_index(
            "uq_device_credentials_active_device",
            ["device_id"],
            unique=True,
            sqlite_where=sa.text("revoked_at IS NULL"),
            postgresql_where=sa.text("revoked_at IS NULL"),
        )
        batch_op.create_index(
            "ix_device_credentials_device_created",
            ["device_id", "created_at"],
            unique=False,
        )

    op.create_table(
        "device_heartbeat_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("message_id", sa.String(length=64), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("device_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("firmware_version", sa.String(length=50), nullable=True),
        sa.Column("source_ip", sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_device_heartbeat_history_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_device_heartbeat_history")),
        sa.UniqueConstraint(
            "device_id",
            "message_id",
            name="uq_device_heartbeat_device_message",
        ),
    )
    with op.batch_alter_table("device_heartbeat_history", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_device_heartbeat_history_device_id"),
            ["device_id"],
            unique=False,
        )
        batch_op.create_index(
            "ix_device_heartbeat_device_received",
            ["device_id", "received_at"],
            unique=False,
        )
        batch_op.create_index(
            "ix_device_heartbeat_received", ["received_at"], unique=False
        )


def downgrade() -> None:
    op.drop_table("device_heartbeat_history")
    op.drop_table("device_credentials")
    op.drop_table("robot_device_associations")
    op.drop_table("robot_user_assignments")
    op.drop_table("devices")
    op.drop_table("robots")
