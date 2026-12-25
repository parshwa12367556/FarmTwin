# M06 – Database Design

Migration: `e6f2c9a4b7d1`, parent `d5e1b8f3a2c4`. Current Alembic head.

## Tables

- `movement_commands`: command_id (unique), robot_id, device_id,
  requested_by_user_id, action, speed_percent, duration_seconds, status,
  reason, request_id, transport_name, expires_at, dispatched_at,
  acknowledged_at, finished_at, ack_message_id, created_at, updated_at.
- `robot_control_states`: one row per robot; emergency_stop_active,
  emergency_stop_at, emergency_stop_by_user_id, emergency_stop_reason,
  obstacle_stop_active, obstacle_stop_at.
- `movement_safety_events`: device_id, message_id, schema_version,
  event_type, recorded_at, received_at, created_at.

## Constraints

- Unique command_id.
- Unique (device_id, request_id) and (device_id, ack_message_id).
- Partial unique index `uq_movement_commands_active_move` prevents two
  active movement commands per device.
- Foreign keys to robots, devices and users with cascade/set null.
- Check constraints for action, status, speed, duration and parameters.

## Migration

Upgrade, downgrade and re-upgrade are supported. No existing M01-M05 data is
modified. No fake movement history is inserted.