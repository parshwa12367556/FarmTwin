"""M06 robot movement and control schema.

Revision ID: e6f2c9a4b7d1
Revises: d5e1b8f3a2c4
Create Date: 2026-12-25
"""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "e6f2c9a4b7d1"
down_revision: Union[str, None] = "d5e1b8f3a2c4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "movement_commands",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("command_id", sa.String(length=48), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("requested_by_user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("speed_percent", sa.Integer(), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("reason", sa.String(length=100), nullable=True),
        sa.Column("request_id", sa.String(length=64), nullable=True),
        sa.Column("transport_name", sa.String(length=32), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("dispatched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ack_message_id", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "action IN ('forward','backward','left','right') "
            "OR action IN ('stop','emergency_stop')",
            name=op.f("ck_movement_commands_action_valid"),
        ),
        sa.CheckConstraint(
            "status IN ('accepted','dispatched','acknowledged','completed',"
            "'rejected','failed','timed_out','cancelled','stopped_safety')",
            name=op.f("ck_movement_commands_status_valid"),
        ),
        sa.CheckConstraint(
            "speed_percent IS NULL OR "
            "(speed_percent >= 1 AND speed_percent <= 100)",
            name=op.f("ck_movement_commands_speed_range"),
        ),
        sa.CheckConstraint(
            "duration_seconds IS NULL OR "
            "(duration_seconds >= 1 AND duration_seconds <= 300)",
            name=op.f("ck_movement_commands_duration_range"),
        ),
        sa.CheckConstraint(
            "(action IN ('forward','backward','left','right') "
            "AND speed_percent IS NOT NULL AND duration_seconds IS NOT NULL) "
            "OR (action IN ('stop','emergency_stop') "
            "AND speed_percent IS NULL AND duration_seconds IS NULL)",
            name=op.f("ck_movement_commands_action_parameters_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["robot_id"],
            ["robots.id"],
            name=op.f("fk_movement_commands_robot_id_robots"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_movement_commands_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_user_id"],
            ["users.id"],
            name=op.f("fk_movement_commands_requested_by_user_id_users"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_movement_commands")),
        sa.UniqueConstraint(
            "command_id", name="uq_movement_commands_command_id"
        ),
        sa.UniqueConstraint(
            "device_id",
            "request_id",
            name="uq_movement_commands_device_request",
        ),
        sa.UniqueConstraint(
            "device_id",
            "ack_message_id",
            name="uq_movement_commands_device_ack",
        ),
    )
    with op.batch_alter_table("movement_commands", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_movement_commands_robot_id"),
            ["robot_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_movement_commands_device_id"),
            ["device_id"],
            unique=False,
        )
        batch_op.create_index(
            "ix_movement_commands_device_created",
            ["device_id", "created_at"],
            unique=False,
        )
        batch_op.create_index(
            "ix_movement_commands_robot_created",
            ["robot_id", "created_at"],
            unique=False,
        )
        batch_op.create_index(
            "uq_movement_commands_active_move",
            ["device_id"],
            unique=True,
            sqlite_where=sa.text(
                "action IN ('forward','backward','left','right') "
                "AND status IN ('accepted','dispatched')"
            ),
            postgresql_where=sa.text(
                "action IN ('forward','backward','left','right') "
                "AND status IN ('accepted','dispatched')"
            ),
        )

    op.create_table(
        "robot_control_states",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=False),
        sa.Column(
            "emergency_stop_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("emergency_stop_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("emergency_stop_by_user_id", sa.Integer(), nullable=True),
        sa.Column("emergency_stop_reason", sa.String(length=200), nullable=True),
        sa.Column(
            "obstacle_stop_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
        sa.Column("obstacle_stop_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "emergency_stop_active IN (true, false)",
            name=op.f("ck_robot_control_states_emergency_stop_active_valid"),
        ),
        sa.CheckConstraint(
            "obstacle_stop_active IN (true, false)",
            name=op.f("ck_robot_control_states_obstacle_stop_active_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["robot_id"],
            ["robots.id"],
            name=op.f("fk_robot_control_states_robot_id_robots"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["emergency_stop_by_user_id"],
            ["users.id"],
            name=op.f(
                "fk_robot_control_states_emergency_stop_by_user_id_users"
            ),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_robot_control_states")),
        sa.UniqueConstraint(
            "robot_id", name="uq_robot_control_states_robot_id"
        ),
    )

    op.create_table(
        "movement_safety_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("message_id", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=16), nullable=False),
        sa.Column("event_type", sa.String(length=20), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "event_type IN ('obstacle_stop','obstacle_clear')",
            name=op.f("ck_movement_safety_events_event_type_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            ["devices.id"],
            name=op.f("fk_movement_safety_events_device_id_devices"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint(
            "id", name=op.f("pk_movement_safety_events")
        ),
        sa.UniqueConstraint(
            "device_id",
            "message_id",
            name="uq_movement_safety_event_device_message",
        ),
    )
    with op.batch_alter_table("movement_safety_events", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_movement_safety_events_device_id"),
            ["device_id"],
            unique=False,
        )
        batch_op.create_index(
            "ix_movement_safety_events_device_received",
            ["device_id", "received_at"],
            unique=False,
        )
        batch_op.create_index(
            "ix_movement_safety_events_received",
            ["received_at"],
            unique=False,
        )


def downgrade() -> None:
    op.drop_table("movement_safety_events")
    op.drop_table("robot_control_states")
    op.drop_table("movement_commands")
