# M05 – Database Design (Environmental Monitoring)

| Field | Value |
|---|---|
| Document ID | M05-DB |
| Title | M05 Environmental Monitoring Database Design |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-25 |

## 1. Summary

M05 adds two tables and one Alembic migration. It does not duplicate M02
devices and does not modify any M01–M04 table, seed, permission or role.

| Item | Value |
|---|---|
| Migration revision | `d5e1b8f3a2c4` |
| Down revision | `c4d9a7e1f2b3` (M04) |
| Tables created | `environment_readings`, `environment_thresholds` |
| Seed data | None (no fake readings or thresholds) |
| Database | Existing SQLite database; foreign keys enabled by M01 engine |

## 2. Tables Created

### 2.1 `environment_readings`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | INTEGER | No | Primary key. |
| `device_id` | INTEGER | No | FK `devices.id`, `ON DELETE CASCADE`; indexed. |
| `message_id` | VARCHAR(64) | No | Device message ID; unique with `device_id`. |
| `schema_version` | VARCHAR(16) | No | Accepted version is `"1"`. |
| `recorded_at` | DATETIME | No | Device timestamp (UTC). |
| `received_at` | DATETIME | No | Server receive timestamp (UTC). |
| `source` | VARCHAR(16) | No | `measured` or `simulated`. |
| `temperature_c` | FLOAT | Yes | Air temperature in °C, -40..80. |
| `humidity_percent` | FLOAT | Yes | Relative humidity in %, 0..100. |
| `rain_status` | VARCHAR(16) | Yes | `dry` or `rain`. |
| `created_at` | DATETIME | No | Row creation time (UTC). |

Constraints:

- `uq_environment_reading_device_message`: unique `(device_id, message_id)`
  (replay protection and concurrent duplicate safety).
- `source_valid`: `source IN ('measured','simulated')`.
- `at_least_one_value`: temperature, humidity or rain status must be non-null.
- `temperature_range`: null or -40 <= value <= 80.
- `humidity_range`: null or 0 <= value <= 100.
- `rain_status_valid`: null or `dry`/`rain`.
- Foreign key to `devices.id` with cascade delete.

Indexes:

- `ix_environment_readings_device_recorded` on `(device_id, recorded_at)` –
  history time-range queries and latest-per-device lookups.
- `ix_environment_readings_device_received` on `(device_id, received_at)`.
- `ix_environment_readings_received` on `(received_at)` – latest timestamp
  for M03 summary/overview.
- `ix_environment_readings_device_id` on `(device_id)` (table definition).

### 2.2 `environment_thresholds`

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | INTEGER | No | Primary key. |
| `device_id` | INTEGER | No | FK `devices.id`, `ON DELETE CASCADE`; unique (one row per device). |
| `temperature_min_c` | FLOAT | Yes | -40..80. |
| `temperature_max_c` | FLOAT | Yes | -40..80. |
| `humidity_min_percent` | FLOAT | Yes | 0..100. |
| `humidity_max_percent` | FLOAT | Yes | 0..100. |
| `updated_by_user_id` | INTEGER | Yes | FK `users.id`, `ON DELETE SET NULL`. |
| `created_at` | DATETIME | No | From shared timestamp mixin. |
| `updated_at` | DATETIME | No | From shared timestamp mixin. |

Constraints:

- Unique `device_id`.
- `temperature_min_range` / `temperature_max_range`: null or -40..80.
- `humidity_min_range` / `humidity_max_range`: null or 0..100.
- `temperature_min_le_max`: nulls allowed, otherwise min <= max.
- `humidity_min_le_max`: nulls allowed, otherwise min <= max.

Thresholds are configuration data only. No alert engine reads them in M05.

## 3. Integrity and Query Patterns

- Latest per device: repository queries readings for the current page of
  device IDs and picks the newest row per device (ordered by `received_at
  DESC, id DESC`), avoiding a per-device query loop.
- History: filtered by `device_id` and optional inclusive `recorded_at`
  range, ordered by `recorded_at DESC, id DESC` with bounded `limit` (<=100)
  and `offset`.
- Duplicate message: the unique constraint turns a replay into
  `IntegrityError`; the service rolls back, commits a replay audit event and
  returns `409 replay_detected`. Concurrent duplicate attempts produce one
  stored row and one success.
- SQLAlchemy ORM expressions with bound parameters are used; no raw SQL.

## 4. Migration, Downgrade and Backup

Migration file:
`backend/migrations/versions/d5e1b8f3a2c4_m05_environment_monitoring.py`.

- `upgrade()` creates both tables, all constraints and indexes. Existing
  M01–M04 tables, rows, permissions (19) and role permissions (30) are
  unchanged.
- `downgrade()` drops `environment_thresholds` and `environment_readings`
  (indexes and constraints drop with the tables). M04 and earlier schema and
  data remain intact. This deletes M05 readings and thresholds, so back up
  before any downgrade.
- Verified by `test_m05_migration_upgrade_downgrade_and_reupgrade`: upgrade
  to head (`d5e1b8f3a2c4`), check tables/indexes/seeds and zero M05 rows,
  downgrade to `c4d9a7e1f2b3`, check M05 tables are gone and M01–M04 tables
  remain, then re-upgrade to head.
- Before upgrading a real database, follow
  `M01_Backup_Restore_Procedure.md`. `test_backup_restore.py` verifies backup,
  restore and upgrade compatibility with the new head.

## 5. Tables Read-Only from Other Modules

M03 reads M05 through the M05 service/repository only (for example
`latest_environment_rows_for_scope`, `latest_received_at`,
`dashboard_service.get_environment_overview`). No other module writes M05
tables. Future M13/M17 alert processing must read thresholds and readings
through M05 contracts rather than duplicating them.

## 6. Retention

No automatic retention or archival policy exists. Readings remain until a
future retention policy (M14/M16) is approved and implemented.
