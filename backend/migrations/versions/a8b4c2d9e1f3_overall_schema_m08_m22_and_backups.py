"""Overall FarmTwin project database schema (M08–M22 + backup audit log).

Revision ID: a8b4c2d9e1f3
Revises: f7a3b9c1d2e4
Create Date: 2026-12-26
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "a8b4c2d9e1f3"
down_revision: Union[str, None] = "f7a3b9c1d2e4"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ---- M08 Smart Irrigation Management ----
    op.create_table(
        "irrigation_events",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("command_id", sa.String(length=48), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=True),
        sa.Column("farm_zone_id", sa.Integer(), nullable=True),
        sa.Column("requested_by_user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=20), nullable=False),
        sa.Column("mode", sa.String(length=16), nullable=False, server_default="manual"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="accepted"),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="manual"),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column("water_liters", sa.Float(), nullable=True),
        sa.Column("reason", sa.String(length=200), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["robot_id"], ["robots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["farm_zone_id"], ["farm_zones.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["requested_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("command_id", name="uq_irrigation_events_command_id"),
        sa.CheckConstraint("action IN ('start','stop','auto_start','auto_stop')", name="irr_event_action_valid"),
        sa.CheckConstraint("mode IN ('manual','scheduled','auto')", name="irr_event_mode_valid"),
        sa.CheckConstraint(
            "status IN ('accepted','dispatched','acknowledged','completed','rejected','failed','timed_out','cancelled','stopped_safety')",
            name="irr_event_status_valid",
        ),
        sa.CheckConstraint("source IN ('measured','simulated','manual','system')", name="irr_event_source_valid"),
        sa.CheckConstraint("duration_seconds IS NULL OR (duration_seconds >= 1 AND duration_seconds <= 3600)", name="irr_event_duration_range"),
        sa.CheckConstraint("water_liters IS NULL OR water_liters >= 0", name="irr_event_water_nonneg"),
    )
    op.create_index("ix_irrigation_events_device_id", "irrigation_events", ["device_id"])
    op.create_index("ix_irrigation_events_robot_id", "irrigation_events", ["robot_id"])
    op.create_index("ix_irrigation_events_farm_zone_id", "irrigation_events", ["farm_zone_id"])
    op.create_index("ix_irrigation_events_device_created", "irrigation_events", ["device_id", "created_at"])
    op.create_index("ix_irrigation_events_robot_created", "irrigation_events", ["robot_id", "created_at"])

    op.create_table(
        "irrigation_schedules",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("farm_zone_id", sa.Integer(), nullable=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("start_time_utc", sa.String(length=8), nullable=False),
        sa.Column("days_of_week", sa.String(length=32), nullable=False, server_default="mon,tue,wed,thu,fri,sat,sun"),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column("min_moisture_percent", sa.Float(), nullable=True),
        sa.Column("max_moisture_percent", sa.Float(), nullable=True),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_zone_id"], ["farm_zones.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", "name", name="uq_irrigation_schedule_device_name"),
        sa.CheckConstraint("duration_seconds >= 1 AND duration_seconds <= 3600", name="irr_sched_duration_range"),
        sa.CheckConstraint("min_moisture_percent IS NULL OR (min_moisture_percent >= 0 AND min_moisture_percent <= 100)", name="irr_sched_min_moist_range"),
        sa.CheckConstraint("max_moisture_percent IS NULL OR (max_moisture_percent >= 0 AND max_moisture_percent <= 100)", name="irr_sched_max_moist_range"),
    )
    op.create_index("ix_irrigation_schedules_device_id", "irrigation_schedules", ["device_id"])
    op.create_index("ix_irrigation_schedules_farm_zone_id", "irrigation_schedules", ["farm_zone_id"])

    op.create_table(
        "irrigation_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("auto_mode_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("min_moisture_percent", sa.Float(), nullable=True),
        sa.Column("max_moisture_percent", sa.Float(), nullable=True),
        sa.Column("max_duration_seconds", sa.Integer(), nullable=False, server_default="300"),
        sa.Column("cooldown_seconds", sa.Integer(), nullable=False, server_default="300"),
        sa.Column("rain_lockout_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("min_tank_level_percent", sa.Float(), nullable=False, server_default="15"),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", name="uq_irrigation_settings_device"),
        sa.CheckConstraint("min_moisture_percent IS NULL OR (min_moisture_percent >= 0 AND min_moisture_percent <= 100)", name="irr_set_min_moist_range"),
        sa.CheckConstraint("max_moisture_percent IS NULL OR (max_moisture_percent >= 0 AND max_moisture_percent <= 100)", name="irr_set_max_moist_range"),
        sa.CheckConstraint("max_duration_seconds >= 1 AND max_duration_seconds <= 3600", name="irr_set_max_duration_range"),
        sa.CheckConstraint("cooldown_seconds >= 0", name="irr_set_cooldown_nonneg"),
        sa.CheckConstraint("min_tank_level_percent >= 0 AND min_tank_level_percent <= 100", name="irr_set_min_tank_range"),
    )
    op.create_index("ix_irrigation_settings_device_id", "irrigation_settings", ["device_id"])

    # ---- M09 Water Tank and Flow Management ----
    op.create_table(
        "water_tank_readings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("message_id", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=16), nullable=False, server_default="1"),
        sa.Column("tank_level_percent", sa.Float(), nullable=False),
        sa.Column("water_liters", sa.Float(), nullable=True),
        sa.Column("tank_capacity_liters", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="measured"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", "message_id", name="uq_water_tank_device_msg"),
        sa.CheckConstraint("tank_level_percent >= 0 AND tank_level_percent <= 100", name="water_tank_level_range"),
        sa.CheckConstraint("water_liters IS NULL OR water_liters >= 0", name="water_tank_liters_nonneg"),
        sa.CheckConstraint("tank_capacity_liters IS NULL OR tank_capacity_liters > 0", name="water_tank_capacity_pos"),
        sa.CheckConstraint("source IN ('measured','simulated')", name="water_tank_source_valid"),
    )
    op.create_index("ix_water_tank_readings_device_id", "water_tank_readings", ["device_id"])
    op.create_index("ix_water_tank_device_received", "water_tank_readings", ["device_id", "received_at"])
    op.create_index("ix_water_tank_received", "water_tank_readings", ["received_at"])

    op.create_table(
        "water_flow_readings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("message_id", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=16), nullable=False, server_default="1"),
        sa.Column("flow_rate_lpm", sa.Float(), nullable=False),
        sa.Column("total_liters", sa.Float(), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="measured"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", "message_id", name="uq_water_flow_device_msg"),
        sa.CheckConstraint("flow_rate_lpm >= 0", name="water_flow_rate_nonneg"),
        sa.CheckConstraint("total_liters IS NULL OR total_liters >= 0", name="water_flow_total_nonneg"),
        sa.CheckConstraint("source IN ('measured','simulated')", name="water_flow_source_valid"),
    )
    op.create_index("ix_water_flow_readings_device_id", "water_flow_readings", ["device_id"])
    op.create_index("ix_water_flow_device_received", "water_flow_readings", ["device_id", "received_at"])
    op.create_index("ix_water_flow_received", "water_flow_readings", ["received_at"])

    op.create_table(
        "water_thresholds",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("min_tank_level_percent", sa.Float(), nullable=True),
        sa.Column("critical_tank_level_percent", sa.Float(), nullable=True),
        sa.Column("max_flow_rate_lpm", sa.Float(), nullable=True),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", name="uq_water_thresholds_device"),
        sa.CheckConstraint("min_tank_level_percent IS NULL OR (min_tank_level_percent >= 0 AND min_tank_level_percent <= 100)", name="water_thr_min_level_range"),
        sa.CheckConstraint("critical_tank_level_percent IS NULL OR (critical_tank_level_percent >= 0 AND critical_tank_level_percent <= 100)", name="water_thr_crit_level_range"),
        sa.CheckConstraint("max_flow_rate_lpm IS NULL OR max_flow_rate_lpm >= 0", name="water_thr_max_flow_nonneg"),
    )
    op.create_index("ix_water_thresholds_device_id", "water_thresholds", ["device_id"])

    # ---- M10 Battery and Solar Power Management ----
    op.create_table(
        "power_readings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=True),
        sa.Column("message_id", sa.String(length=64), nullable=False),
        sa.Column("schema_version", sa.String(length=16), nullable=False, server_default="1"),
        sa.Column("battery_percent", sa.Float(), nullable=True),
        sa.Column("battery_voltage", sa.Float(), nullable=True),
        sa.Column("battery_current_a", sa.Float(), nullable=True),
        sa.Column("solar_voltage", sa.Float(), nullable=True),
        sa.Column("solar_current_a", sa.Float(), nullable=True),
        sa.Column("solar_charging", sa.Boolean(), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="measured"),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["robot_id"], ["robots.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", "message_id", name="uq_power_reading_device_msg"),
        sa.CheckConstraint("battery_percent IS NULL OR (battery_percent >= 0 AND battery_percent <= 100)", name="power_battery_pct_range"),
        sa.CheckConstraint("battery_voltage IS NULL OR battery_voltage >= 0", name="power_battery_volt_nonneg"),
        sa.CheckConstraint("solar_voltage IS NULL OR solar_voltage >= 0", name="power_solar_volt_nonneg"),
        sa.CheckConstraint("solar_current_a IS NULL OR solar_current_a >= 0", name="power_solar_curr_nonneg"),
        sa.CheckConstraint("source IN ('measured','simulated')", name="power_source_valid"),
    )
    op.create_index("ix_power_readings_device_id", "power_readings", ["device_id"])
    op.create_index("ix_power_readings_robot_id", "power_readings", ["robot_id"])
    op.create_index("ix_power_readings_device_received", "power_readings", ["device_id", "received_at"])
    op.create_index("ix_power_readings_robot_received", "power_readings", ["robot_id", "received_at"])

    op.create_table(
        "power_thresholds",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("low_battery_percent", sa.Float(), nullable=True),
        sa.Column("critical_battery_percent", sa.Float(), nullable=True),
        sa.Column("low_voltage", sa.Float(), nullable=True),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", name="uq_power_thresholds_device"),
        sa.CheckConstraint("low_battery_percent IS NULL OR (low_battery_percent >= 0 AND low_battery_percent <= 100)", name="power_thr_low_pct_range"),
        sa.CheckConstraint("critical_battery_percent IS NULL OR (critical_battery_percent >= 0 AND critical_battery_percent <= 100)", name="power_thr_crit_pct_range"),
        sa.CheckConstraint("low_voltage IS NULL OR low_voltage >= 0", name="power_thr_low_volt_nonneg"),
    )
    op.create_index("ix_power_thresholds_device_id", "power_thresholds", ["device_id"])

    # ---- M11 Real-Time Digital Twin ----
    op.create_table(
        "digital_twin_states",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=False),
        sa.Column("farm_boundary_id", sa.Integer(), nullable=True),
        sa.Column("operational_mode", sa.String(length=32), nullable=False, server_default="idle"),
        sa.Column("sync_status", sa.String(length=16), nullable=False, server_default="no_data"),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="derived"),
        sa.Column("state_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("revision", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["robot_id"], ["robots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["farm_boundary_id"], ["farm_boundaries.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("robot_id", name="uq_digital_twin_state_robot"),
        sa.CheckConstraint("sync_status IN ('synced','stale','offline','no_data')", name="twin_sync_status_valid"),
        sa.CheckConstraint("source IN ('measured','simulated','derived')", name="twin_source_valid"),
        sa.CheckConstraint("revision >= 1", name="twin_revision_pos"),
    )
    op.create_index("ix_digital_twin_states_robot_id", "digital_twin_states", ["robot_id"])
    op.create_index("ix_digital_twin_states_farm_boundary_id", "digital_twin_states", ["farm_boundary_id"])

    op.create_table(
        "digital_twin_snapshots",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("sync_status", sa.String(length=16), nullable=False),
        sa.Column("state_json", sa.Text(), nullable=False),
        sa.Column("reason", sa.String(length=200), nullable=True),
        sa.Column("captured_by_user_id", sa.Integer(), nullable=True),
        sa.Column("captured_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["robot_id"], ["robots.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["captured_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("robot_id", "revision", name="uq_digital_twin_snapshot_rev"),
        sa.CheckConstraint("sync_status IN ('synced','stale','offline','no_data')", name="twin_snap_sync_status_valid"),
    )
    op.create_index("ix_digital_twin_snapshots_robot_id", "digital_twin_snapshots", ["robot_id"])
    op.create_index("ix_digital_twin_snapshots_robot_captured", "digital_twin_snapshots", ["robot_id", "captured_at"])

    # ---- M12 IoT and Communication Management ----
    op.create_table(
        "iot_messages",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=True),
        sa.Column("direction", sa.String(length=12), nullable=False),
        sa.Column("protocol", sa.String(length=12), nullable=False),
        sa.Column("topic", sa.String(length=200), nullable=False),
        sa.Column("message_id", sa.String(length=64), nullable=False),
        sa.Column("payload_size_bytes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("device_id", "direction", "message_id", name="uq_iot_msg_device_dir_id"),
        sa.CheckConstraint("direction IN ('inbound','outbound')", name="iot_msg_direction_valid"),
        sa.CheckConstraint("protocol IN ('mqtt','http','sse')", name="iot_msg_protocol_valid"),
        sa.CheckConstraint("status IN ('received','published','acknowledged','rejected','failed')", name="iot_msg_status_valid"),
        sa.CheckConstraint("payload_size_bytes >= 0", name="iot_msg_size_nonneg"),
    )
    op.create_index("ix_iot_messages_device_id", "iot_messages", ["device_id"])
    op.create_index("ix_iot_messages_topic_received", "iot_messages", ["topic", "received_at"])
    op.create_index("ix_iot_messages_device_received", "iot_messages", ["device_id", "received_at"])

    op.create_table(
        "iot_broker_status",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("broker_name", sa.String(length=64), nullable=False),
        sa.Column("host", sa.String(length=255), nullable=True),
        sa.Column("port", sa.Integer(), nullable=False, server_default="8883"),
        sa.Column("tls_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="not_integrated"),
        sa.Column("last_connected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.String(length=255), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("broker_name", name="uq_iot_broker_name"),
        sa.CheckConstraint("port >= 1 AND port <= 65535", name="iot_broker_port_range"),
        sa.CheckConstraint("status IN ('connected','disconnected','degraded','not_integrated')", name="iot_broker_status_valid"),
    )

    # ---- M13 Alerts & Notifications and M17 Safety & Faults ----
    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("alert_uid", sa.String(length=48), nullable=False),
        sa.Column("module", sa.String(length=16), nullable=False),
        sa.Column("category", sa.String(length=40), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="open"),
        sa.Column("message", sa.String(length=500), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=True),
        sa.Column("device_id", sa.Integer(), nullable=True),
        sa.Column("farm_zone_id", sa.Integer(), nullable=True),
        sa.Column("dedup_key", sa.String(length=120), nullable=True),
        sa.Column("source", sa.String(length=16), nullable=False, server_default="system"),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("triggered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("acknowledged_by_user_id", sa.Integer(), nullable=True),
        sa.Column("acknowledged_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cleared_by_user_id", sa.Integer(), nullable=True),
        sa.Column("cleared_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["robot_id"], ["robots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["farm_zone_id"], ["farm_zones.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["acknowledged_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["cleared_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("alert_uid", name="uq_alerts_uid"),
        sa.CheckConstraint("severity IN ('info','warning','critical')", name="alert_severity_valid"),
        sa.CheckConstraint("status IN ('open','acknowledged','cleared')", name="alert_status_valid"),
        sa.CheckConstraint("source IN ('measured','simulated','system')", name="alert_source_valid"),
    )
    op.create_index("ix_alerts_robot_id", "alerts", ["robot_id"])
    op.create_index("ix_alerts_device_id", "alerts", ["device_id"])
    op.create_index("ix_alerts_dedup_key", "alerts", ["dedup_key"])
    op.create_index("ix_alerts_status_severity", "alerts", ["status", "severity"])
    op.create_index("ix_alerts_device_triggered", "alerts", ["device_id", "triggered_at"])
    op.create_index("ix_alerts_robot_triggered", "alerts", ["robot_id", "triggered_at"])

    op.create_table(
        "alert_rules",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("module", sa.String(length=16), nullable=False),
        sa.Column("metric", sa.String(length=64), nullable=False),
        sa.Column("operator", sa.String(length=4), nullable=False),
        sa.Column("threshold_value", sa.Float(), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("cooldown_seconds", sa.Integer(), nullable=False, server_default="300"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_alert_rules_name"),
        sa.CheckConstraint("operator IN ('<','<=','>','>=','==','!=')", name="alert_rule_op_valid"),
        sa.CheckConstraint("severity IN ('info','warning','critical')", name="alert_rule_sev_valid"),
        sa.CheckConstraint("cooldown_seconds >= 0", name="alert_rule_cooldown_nonneg"),
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("alert_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("channel", sa.String(length=16), nullable=False, server_default="in_app"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["alert_id"], ["alerts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint("channel IN ('in_app','email','sms','webhook')", name="notif_channel_valid"),
        sa.CheckConstraint("status IN ('pending','sent','failed','read')", name="notif_status_valid"),
    )
    op.create_index("ix_notifications_alert_id", "notifications", ["alert_id"])
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_user_status", "notifications", ["user_id", "status"])

    op.create_table(
        "safety_faults",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("fault_uid", sa.String(length=48), nullable=False),
        sa.Column("robot_id", sa.Integer(), nullable=True),
        sa.Column("device_id", sa.Integer(), nullable=True),
        sa.Column("fault_type", sa.String(length=48), nullable=False),
        sa.Column("severity", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_by_user_id", sa.Integer(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("resolution_note", sa.String(length=300), nullable=True),
        sa.ForeignKeyConstraint(["robot_id"], ["robots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["resolved_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("fault_uid", name="uq_safety_faults_uid"),
        sa.CheckConstraint("severity IN ('warning','critical','emergency')", name="fault_severity_valid"),
        sa.CheckConstraint("status IN ('active','acknowledged','resolved')", name="fault_status_valid"),
    )
    op.create_index("ix_safety_faults_robot_id", "safety_faults", ["robot_id"])
    op.create_index("ix_safety_faults_device_id", "safety_faults", ["device_id"])
    op.create_index("ix_safety_faults_robot_detected", "safety_faults", ["robot_id", "detected_at"])
    op.create_index("ix_safety_faults_status", "safety_faults", ["status"])

    # ---- M14 Analytics & Retention, M15 Reports, M16 Settings ----
    op.create_table(
        "telemetry_aggregates",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("bucket_type", sa.String(length=12), nullable=False),
        sa.Column("metric_group", sa.String(length=20), nullable=False),
        sa.Column("device_id", sa.Integer(), nullable=False),
        sa.Column("bucket_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("sample_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("metrics_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("source", sa.String(length=12), nullable=False, server_default="measured"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("bucket_type", "metric_group", "device_id", "bucket_start", name="uq_telemetry_agg_bucket"),
        sa.CheckConstraint("bucket_type IN ('hourly','daily')", name="agg_bucket_type_valid"),
        sa.CheckConstraint("metric_group IN ('soil','environment','water','power','location')", name="agg_metric_group_valid"),
        sa.CheckConstraint("sample_count >= 0", name="agg_sample_count_nonneg"),
        sa.CheckConstraint("source IN ('measured','simulated','mixed')", name="agg_source_valid"),
    )
    op.create_index("ix_telemetry_aggregates_device_id", "telemetry_aggregates", ["device_id"])
    op.create_index("ix_telemetry_agg_group_start", "telemetry_aggregates", ["metric_group", "bucket_start"])

    op.create_table(
        "retention_policies",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("table_name", sa.String(length=64), nullable=False),
        sa.Column("retention_days", sa.Integer(), nullable=False),
        sa.Column("archive_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("auto_delete_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("last_pruned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("table_name", name="uq_retention_policy_table"),
        sa.CheckConstraint("retention_days >= 1", name="ret_policy_days_pos"),
    )

    op.create_table(
        "report_jobs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("report_uid", sa.String(length=48), nullable=False),
        sa.Column("requested_by_user_id", sa.Integer(), nullable=True),
        sa.Column("report_type", sa.String(length=48), nullable=False),
        sa.Column("format", sa.String(length=12), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("filter_json", sa.Text(), nullable=True),
        sa.Column("file_path", sa.String(length=500), nullable=True),
        sa.Column("file_sha256", sa.String(length=64), nullable=True),
        sa.Column("row_count", sa.Integer(), nullable=True),
        sa.Column("error_message", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["requested_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("report_uid", name="uq_report_jobs_uid"),
        sa.CheckConstraint("format IN ('csv','json','pdf')", name="report_format_valid"),
        sa.CheckConstraint("status IN ('pending','running','completed','failed')", name="report_status_valid"),
        sa.CheckConstraint("row_count IS NULL OR row_count >= 0", name="report_row_count_nonneg"),
    )
    op.create_index("ix_report_jobs_user_created", "report_jobs", ["requested_by_user_id", "created_at"])

    op.create_table(
        "system_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("value_json", sa.Text(), nullable=False, server_default="null"),
        sa.Column("category", sa.String(length=40), nullable=False, server_default="general"),
        sa.Column("description", sa.String(length=255), nullable=True),
        sa.Column("is_sensitive", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("updated_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key", name="uq_system_settings_key"),
    )

    op.create_table(
        "user_settings",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("key", sa.String(length=80), nullable=False),
        sa.Column("value_json", sa.Text(), nullable=False, server_default="null"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "key", name="uq_user_settings_user_key"),
    )
    op.create_index("ix_user_settings_user_id", "user_settings", ["user_id"])

    # ---- M19–M22 AI Modules (metadata only) ----
    op.create_table(
        "ai_model_registry",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("model_name", sa.String(length=80), nullable=False),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column("task_type", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="draft"),
        sa.Column("artifact_path", sa.String(length=500), nullable=True),
        sa.Column("artifact_sha256", sa.String(length=64), nullable=True),
        sa.Column("confidence_threshold", sa.Float(), nullable=False, server_default="0.7"),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("registered_by_user_id", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["registered_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("model_name", "model_version", name="uq_ai_model_name_ver"),
        sa.CheckConstraint("task_type IN ('crop_disease','pest_risk','nutrient_deficiency','advisory')", name="ai_model_task_valid"),
        sa.CheckConstraint("status IN ('draft','active','deprecated','disabled')", name="ai_model_status_valid"),
        sa.CheckConstraint("confidence_threshold >= 0 AND confidence_threshold <= 1", name="ai_model_conf_thr_range"),
    )

    op.create_table(
        "ai_uploaded_images",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("image_uid", sa.String(length=48), nullable=False),
        sa.Column("uploaded_by_user_id", sa.Integer(), nullable=True),
        sa.Column("farm_zone_id", sa.Integer(), nullable=True),
        sa.Column("robot_id", sa.Integer(), nullable=True),
        sa.Column("device_id", sa.Integer(), nullable=True),
        sa.Column("storage_path", sa.String(length=500), nullable=False),
        sa.Column("mime_type", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="stored"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["uploaded_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["farm_zone_id"], ["farm_zones.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["robot_id"], ["robots.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("image_uid", name="uq_ai_uploaded_images_uid"),
        sa.CheckConstraint("size_bytes > 0", name="ai_image_size_pos"),
        sa.CheckConstraint("status IN ('stored','quarantined','deleted')", name="ai_image_status_valid"),
    )
    op.create_index("ix_ai_images_user_created", "ai_uploaded_images", ["uploaded_by_user_id", "created_at"])

    op.create_table(
        "ai_inference_results",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("result_uid", sa.String(length=48), nullable=False),
        sa.Column("task_type", sa.String(length=24), nullable=False),
        sa.Column("model_id", sa.Integer(), nullable=True),
        sa.Column("model_name", sa.String(length=80), nullable=False),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("abstain", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("image_id", sa.Integer(), nullable=True),
        sa.Column("device_id", sa.Integer(), nullable=True),
        sa.Column("farm_zone_id", sa.Integer(), nullable=True),
        sa.Column("requested_by_user_id", sa.Integer(), nullable=True),
        sa.Column("prediction_label", sa.String(length=120), nullable=True),
        sa.Column("risk_level", sa.String(length=16), nullable=True),
        sa.Column("result_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="completed"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["model_id"], ["ai_model_registry.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["image_id"], ["ai_uploaded_images.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["device_id"], ["devices.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["farm_zone_id"], ["farm_zones.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["requested_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("result_uid", name="uq_ai_inference_results_uid"),
        sa.CheckConstraint("task_type IN ('crop_disease','pest_risk','nutrient_deficiency','advisory')", name="ai_result_task_valid"),
        sa.CheckConstraint("confidence >= 0 AND confidence <= 1", name="ai_result_conf_range"),
        sa.CheckConstraint("risk_level IS NULL OR risk_level IN ('low','medium','high','critical','unknown')", name="ai_result_risk_valid"),
        sa.CheckConstraint("latency_ms IS NULL OR latency_ms >= 0", name="ai_result_latency_nonneg"),
        sa.CheckConstraint("status IN ('completed','abstained','failed')", name="ai_result_status_valid"),
    )
    op.create_index("ix_ai_results_task_created", "ai_inference_results", ["task_type", "created_at"])
    op.create_index("ix_ai_results_device_created", "ai_inference_results", ["device_id", "created_at"])

    op.create_table(
        "ai_advisories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("advisory_uid", sa.String(length=48), nullable=False),
        sa.Column("inference_result_id", sa.Integer(), nullable=True),
        sa.Column("farm_zone_id", sa.Integer(), nullable=True),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("category", sa.String(length=20), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("recommendation_text", sa.Text(), nullable=False),
        sa.Column("safety_notice", sa.String(length=500), nullable=True),
        sa.Column("source_model", sa.String(length=120), nullable=True),
        sa.Column("reviewed_by_user_id", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="draft"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["inference_result_id"], ["ai_inference_results.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["farm_zone_id"], ["farm_zones.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("advisory_uid", name="uq_ai_advisories_uid"),
        sa.CheckConstraint("category IN ('disease','pest','nutrient','irrigation','general')", name="ai_advisory_cat_valid"),
        sa.CheckConstraint("status IN ('draft','active','acknowledged','dismissed')", name="ai_advisory_status_valid"),
    )
    op.create_index("ix_ai_advisories_zone_status", "ai_advisories", ["farm_zone_id", "status"])

    # ---- Backup & Restore Audit Records ----
    op.create_table(
        "backup_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("backup_uid", sa.String(length=48), nullable=False),
        sa.Column("filename", sa.String(length=200), nullable=False),
        sa.Column("file_path", sa.String(length=500), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("alembic_revision", sa.String(length=32), nullable=True),
        sa.Column("integrity_check_result", sa.String(length=64), nullable=False),
        sa.Column("foreign_key_check_ok", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("backup_type", sa.String(length=20), nullable=False, server_default="manual"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="created"),
        sa.Column("table_counts_json", sa.Text(), nullable=False, server_default="{}"),
        sa.Column("created_by_user_id", sa.Integer(), nullable=True),
        sa.Column("notes", sa.String(length=300), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("restored_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("backup_uid", name="uq_backup_records_uid"),
        sa.CheckConstraint("size_bytes >= 0", name="backup_size_nonneg"),
        sa.CheckConstraint("backup_type IN ('manual','pre_migration','scheduled','pre_restore')", name="backup_type_valid"),
        sa.CheckConstraint("status IN ('created','verified','restored','failed','pruned')", name="backup_status_valid"),
    )
    op.create_index("ix_backup_records_created", "backup_records", ["created_at"])

    # ---- Seed non-secret baseline defaults ----
    now = datetime.now(timezone.utc)
    broker_table = sa.table(
        "iot_broker_status",
        sa.column("broker_name", sa.String),
        sa.column("host", sa.String),
        sa.column("port", sa.Integer),
        sa.column("tls_enabled", sa.Boolean),
        sa.column("status", sa.String),
        sa.column("checked_at", sa.DateTime(timezone=True)),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        broker_table,
        [{
            "broker_name": "default_mqtt",
            "host": None,
            "port": 8883,
            "tls_enabled": True,
            "status": "not_integrated",
            "checked_at": now,
            "created_at": now,
            "updated_at": now,
        }],
    )

    retention_defaults = [
        ("soil_readings", 365),
        ("environment_readings", 365),
        ("robot_locations", 180),
        ("water_tank_readings", 365),
        ("water_flow_readings", 365),
        ("power_readings", 365),
        ("device_heartbeat_history", 30),
        ("iot_messages", 90),
    ]
    retention_table = sa.table(
        "retention_policies",
        sa.column("table_name", sa.String),
        sa.column("retention_days", sa.Integer),
        sa.column("archive_enabled", sa.Boolean),
        sa.column("auto_delete_enabled", sa.Boolean),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        retention_table,
        [
            {
                "table_name": table_name,
                "retention_days": days,
                "archive_enabled": True,
                "auto_delete_enabled": False,
                "created_at": now,
                "updated_at": now,
            }
            for table_name, days in retention_defaults
        ],
    )

    settings_defaults = [
        ("farm.timezone", '"UTC"', "general", "Default display timezone for FarmTwin records"),
        ("backup.keep_last", "10", "backup", "Minimum recent verified backups retained during pruning"),
        ("backup.directory", '"backups"', "backup", "Protected directory outside web root for SQLite backups"),
        ("telemetry.archive_enabled", "true", "retention", "Archive telemetry into aggregates before any deletion"),
    ]
    settings_table = sa.table(
        "system_settings",
        sa.column("key", sa.String),
        sa.column("value_json", sa.Text),
        sa.column("category", sa.String),
        sa.column("description", sa.String),
        sa.column("is_sensitive", sa.Boolean),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    op.bulk_insert(
        settings_table,
        [
            {
                "key": key,
                "value_json": val,
                "category": cat,
                "description": desc,
                "is_sensitive": False,
                "created_at": now,
                "updated_at": now,
            }
            for key, val, cat, desc in settings_defaults
        ],
    )


def downgrade() -> None:
    op.drop_table("backup_records")
    op.drop_table("ai_advisories")
    op.drop_table("ai_inference_results")
    op.drop_table("ai_uploaded_images")
    op.drop_table("ai_model_registry")
    op.drop_table("user_settings")
    op.drop_table("system_settings")
    op.drop_table("report_jobs")
    op.drop_table("retention_policies")
    op.drop_table("telemetry_aggregates")
    op.drop_table("safety_faults")
    op.drop_table("notifications")
    op.drop_table("alert_rules")
    op.drop_table("alerts")
    op.drop_table("iot_broker_status")
    op.drop_table("iot_messages")
    op.drop_table("digital_twin_snapshots")
    op.drop_table("digital_twin_states")
    op.drop_table("power_thresholds")
    op.drop_table("power_readings")
    op.drop_table("water_thresholds")
    op.drop_table("water_flow_readings")
    op.drop_table("water_tank_readings")
    op.drop_table("irrigation_settings")
    op.drop_table("irrigation_schedules")
    op.drop_table("irrigation_events")
