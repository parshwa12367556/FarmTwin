# M02 – Database Design

| Field | Value |
|---|---|
| Document ID | M02-DB |
| Title | M02 Robot and Device Management Database Design |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-23 |

## 1. Database and migration

- Engine: SQLite only through SQLAlchemy; no other database is introduced.
- Alembic revision: `b8e4f1c2a9d7` (`m02_robot_device_management`).
- Parent revision: `ef0620edcd78` (M01 initial schema).
- Upgrade creates six tables and indexes. Downgrade drops only those six
  tables, leaving all M01 data and schema intact.
- No M01 permission rows were added or changed; permission counts remain 19
  permissions and 30 role-permission mappings.
- Foreign keys are enabled by the existing connection setup. Business tables do
  not cascade-delete robot/device association history.

## 2. Tables

### 2.1 `robots`

| Column | Type / constraint |
|---|---|
| `id` | Integer primary key |
| `robot_uid` | String(32), unique index, not null |
| `name` | String(100), not null |
| `model` | String(100), nullable |
| `description` | String(500), nullable |
| `status` | String(20), not null, default `active`; check `active`/`inactive` |
| `operational_status` | String(20), not null, default `idle`; check `idle`/`operating`/`maintenance`/`fault` |
| `created_by_user_id` | FK `users.id` ON DELETE SET NULL |
| `created_at`, `updated_at` | UTC timestamps, not null |

Indexes: unique `ix_robots_robot_uid`, `ix_robots_status`,
`ix_robots_operational_status`.

### 2.2 `robot_user_assignments`

| Column | Type / constraint |
|---|---|
| `id` | Integer primary key |
| `robot_id` | FK `robots.id` ON DELETE CASCADE, not null |
| `user_id` | FK `users.id` ON DELETE CASCADE, not null |
| `assigned_by_user_id` | FK `users.id` ON DELETE SET NULL |
| `assigned_at` | UTC timestamp, not null |
| `removed_at` | UTC timestamp, nullable |

Partial unique index `uq_robot_user_assignments_active` on
`(robot_id, user_id)` where `removed_at IS NULL` prevents duplicate active
assignments while keeping removed rows. Other indexes: user active lookup and
robot lookup.

### 2.3 `devices`

| Column | Type / constraint |
|---|---|
| `id` | Integer primary key |
| `device_id` | String(32), unique index, not null |
| `name` | String(100), not null |
| `device_type` | String(20), not null, default `rover`; check `rover`/`simulator` |
| `description` | String(500), nullable |
| `firmware_version` | String(50), nullable |
| `configuration_json` | Text, nullable; validated JSON, max 4096 bytes by default, no secret-like keys |
| `status` | String(20), not null, default `active`; check `active`/`inactive` |
| `last_seen_at` | UTC timestamp, nullable |
| `last_ip` | String(64), nullable |
| `created_by_user_id` | FK `users.id` ON DELETE SET NULL |
| `created_at`, `updated_at` | UTC timestamps, not null |

Indexes: unique `ix_devices_device_id`, `ix_devices_status`,
`ix_devices_type`, `ix_devices_last_seen`.

### 2.4 `device_credentials`

| Column | Type / constraint |
|---|---|
| `id` | Integer primary key |
| `device_id` | FK `devices.id` ON DELETE CASCADE, not null |
| `secret_hash` | String(64), unique, not null |
| `created_by_user_id` | FK `users.id` ON DELETE SET NULL |
| `created_at` | UTC timestamp, not null |
| `last_used_at` | UTC timestamp, nullable |
| `revoked_at` | UTC timestamp, nullable |
| `revoked_reason` | String(100), nullable |
| `revoked_by_user_id` | FK `users.id` ON DELETE SET NULL |

Partial unique index `uq_device_credentials_active_device` on `device_id`
where `revoked_at IS NULL` permits only one active credential per device.
Other indexes: device, device+created.

### 2.5 `robot_device_associations`

| Column | Type / constraint |
|---|---|
| `id` | Integer primary key |
| `robot_id` | FK `robots.id` ON DELETE RESTRICT, not null |
| `device_id` | FK `devices.id` ON DELETE RESTRICT, not null |
| `assigned_by_user_id` | FK `users.id` ON DELETE SET NULL |
| `assigned_at` | UTC timestamp, not null |
| `released_at` | UTC timestamp, nullable |
| `release_reason` | String(100), nullable |

Partial unique index `uq_robot_device_assoc_active_device` on `device_id`
where `released_at IS NULL` allows at most one active robot per device.
History rows remain after release. Other indexes: robot+assigned,
device+assigned, and foreign-key indexes.

### 2.6 `device_heartbeat_history`

| Column | Type / constraint |
|---|---|
| `id` | Integer primary key |
| `device_id` | FK `devices.id` ON DELETE CASCADE, not null |
| `message_id` | String(64), not null |
| `received_at` | UTC timestamp, not null |
| `device_timestamp` | UTC timestamp, nullable |
| `firmware_version` | String(50), nullable |
| `source_ip` | String(64), nullable |

Unique constraint `uq_device_heartbeat_device_message` on
`(device_id, message_id)` enforces replay protection per device. Indexes:
device+received and received.

## 3. Integrity and rollback

- Foreign-key and unique constraints are covered by
  `backend/tests/database/test_m02_database.py`.
- Failed service validation writes no partial device/credential rows
  (transaction rollback test).
- Existing M01 backup/restore test was updated only for the new Alembic head
  revision and continues to pass; it confirms a restored database migrates to
  head cleanly.
