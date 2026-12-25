# M03 – Database Design and Changes

| Field | Value |
|---|---|
| Document ID | M03-DB |
| Title | M03 Main Dashboard Database Design and Migration Record |
| Version | 1.0.0 |
| Status | No database changes |
| Date | 2026-12-24 |

## 1. Summary

M03 creates **no new tables**, **no new columns**, **no new indexes** and **no
Alembic migration**. It reuses the existing SQLite schema from M01 and M02.

Current Alembic head (after M04) is:

- `c4d9a7e1f2b3` – M04 soil monitoring (`down_revision b8e4f1c2a9d7`).
- `d5e1b8f3a2c4` – M05 environmental monitoring (`down_revision c4d9a7e1f2b3`);
  current head. M03 itself still adds no table.
- `b8e4f1c2a9d7` – M02 robot and device management (`down_revision
  ef0620edcd78`).

M03 itself adds no objects. It reads the M01/M02 baseline tables and the M04
soil tables for `/dashboard/soil-overview`.

## 2. Existing tables read by M03

| Table | Read purpose |
|---|---|
| `users` | Caller profile, actor username for activity feed, status |
| `roles`, `permissions`, `role_permissions`, `user_roles` | Permission guard (`dashboard:view`) via existing M01 dependency |
| `robots` | Robot overview, summary counts |
| `robot_user_assignments` | Non-admin robot scope |
| `devices` | Device overview, summary counts, online state from `last_seen_at` |
| `robot_device_associations` | Active robot-device link, device scope, associated robot/device display |
| `soil_readings`, `soil_calibrations` | Latest soil reading and calibration for `/dashboard/soil-overview` (M04 tables read only; M03 writes nothing) |
| `auth_audit_events` | Recent activities feed |

Tables not read by M03: `auth_sessions` (used indirectly by M01 auth),
`mfa_credentials`, `password_reset_tokens`, `password_history`,
`device_credentials`, `device_heartbeat_history`. Credential and heartbeat
history tables are not queried by dashboard overviews; only the device
`last_seen_at` field is used for connectivity.

## 3. Query and index usage

- Existing robot/device/association indexes support scope joins and status
  filters.
- `devices.last_seen_at` index supports online/offline summary and filtering.
- Existing audit indexes support ordering and event-type filtering:
  `ix_auth_audit_event_type_created`, `ix_auth_audit_actor_created` and
  `ix_auth_audit_events_created_at`.
- Non-admin activity scoping uses `json_extract` on `metadata_json` for
  `robot_uid` and `device_id`; no dedicated index exists. See performance and
  security limitations.

## 4. Integrity and constraints

M03 adds no constraints because it adds no schema objects. It relies on
existing M01/M02 constraints:

- unique robot UID and device ID;
- foreign keys on robot assignments and robot-device associations;
- partial unique active assignment/association indexes;
- check constraints on status, operational status and device type;
- append-only audit table triggers;
- UTC timestamps stored through SQLAlchemy.

## 5. Migration and backup statement

- No `alembic upgrade` is required for M03 beyond the existing M02 head.
- No destructive migration, table drop or data deletion was run.
- The fresh-database migration test `test_m03_keeps_dashboard_stateless_and_schema_evolves_through_m04`
  runs `alembic upgrade head`, confirms the head revision is
  `d5e1b8f3a2c4`, confirms no dashboard table exists, confirms only the four
  M04 soil tables were added and confirms the 19 permissions / 30
  role-permission mappings stay unchanged.
- Existing backup/restore and migration compatibility tests from M01/M02
  continue to pass in the full backend regression.
