# M04 – Database Design and Migration Record

| Field | Value |
|---|---|
| Document ID | M04-DB |
| Title | M04 Soil Monitoring Database Design and Migration Record |
| Version | 1.0.0 |
| Status | Implemented and tested |
| Date | 2026-12-24 |

## 1. Summary

M04 adds four tables in one Alembic migration and seeds seven approved crop
profiles (with no threshold values). No M01/M02 table, column, index, constraint
or seed row is changed.

Alembic revision:

- Revision ID `c4d9a7e1f2b3` – M04 soil monitoring.
- `down_revision` `b8e4f1c2a9d7` – M02 robot and device management.

## 2. Tables created

### 2.1 `soil_readings`

| Column | Type | Rules |
|---|---|---|
| `id` | Integer | Primary key |
| `device_id` | Integer | Not null, FK `devices.id` (ON DELETE CASCADE), indexed |
| `message_id` | String(64) | Not null |
| `schema_version` | String(16) | Not null |
| `recorded_at` | DateTime(timezone=True) | Not null (device time, UTC) |
| `received_at` | DateTime(timezone=True) | Not null (server time, UTC) |
| `source` | String(16) | Not null; check `measured`/`simulated` |
| `soil_moisture_raw` | Float | Nullable; 0–100 when set |
| `soil_ph_raw` | Float | Nullable; 0–14 when set |
| `soil_moisture_calibrated` | Float | Nullable; 0–100 when set |
| `soil_ph_calibrated` | Float | Nullable; 0–14 when set |
| `calibration_id` | Integer | Nullable, FK `soil_calibrations.id` (ON DELETE SET NULL) |
| `created_at` | DateTime(timezone=True) | Not null |

Constraints:

- Unique `uq_soil_reading_device_message` on `(device_id, message_id)`.
- Check: source valid; at least one raw value present; raw and calibrated
  range checks.

Indexes: `ix_soil_readings_device_recorded` (`device_id`, `recorded_at`),
`ix_soil_readings_device_received` (`device_id`, `received_at`),
`ix_soil_readings_received` (`received_at`), plus `device_id`.

### 2.2 `soil_calibrations`

| Column | Type | Rules |
|---|---|---|
| `id` | Integer | Primary key |
| `device_id` | Integer | Not null, FK `devices.id` (CASCADE), indexed |
| `moisture_slope` | Float | Not null, default 1.0, check > 0 |
| `moisture_offset` | Float | Not null, default 0.0 |
| `ph_slope` | Float | Not null, default 1.0, check > 0 |
| `ph_offset` | Float | Not null, default 0.0 |
| `calibrated_at` | DateTime(timezone=True) | Not null |
| `created_by_user_id` | Integer | Nullable, FK `users.id` (SET NULL) |
| `created_at` | DateTime(timezone=True) | Not null |

Index: `ix_soil_calibrations_device_calibrated` (`device_id`,
`calibrated_at`).

### 2.3 `soil_thresholds`

| Column | Type | Rules |
|---|---|---|
| `id` | Integer | Primary key |
| `device_id` | Integer | Not null, unique, FK `devices.id` (CASCADE) |
| `moisture_min_percent` | Float | Nullable; 0–100 when set |
| `moisture_max_percent` | Float | Nullable; 0–100 when set |
| `ph_min` | Float | Nullable; 0–14 when set |
| `ph_max` | Float | Nullable; 0–14 when set |
| `updated_by_user_id` | Integer | Nullable, FK `users.id` (SET NULL) |
| `created_at`, `updated_at` | DateTime(timezone=True) | Not null |

Constraints: unique `device_id`; range checks; `moisture_min_percent <=
moisture_max_percent` when both set; `ph_min <= ph_max` when both set.

### 2.4 `soil_crop_profiles`

| Column | Type | Rules |
|---|---|---|
| `id` | Integer | Primary key |
| `crop_code` | String(16) | Not null, unique, indexed |
| `crop_name` | String(64) | Not null |
| `moisture_min_percent`, `moisture_max_percent` | Float | Nullable; 0–100 |
| `ph_min`, `ph_max` | Float | Nullable; 0–14 |
| `updated_by_user_id` | Integer | Nullable, FK `users.id` (SET NULL) |
| `created_at`, `updated_at` | DateTime(timezone=True) | Not null |

Constraints: range checks and min <= max checks.

Seeded rows (all threshold columns NULL):

| `crop_code` | `crop_name` |
|---|---|
| `CR-SC` | Sugarcane |
| `CR-PD` | Paddy (Rice) |
| `CR-GN` | Groundnut |
| `CR-TU` | Turmeric |
| `CR-CH` | Chilli |
| `CR-JW` | Jowar |
| `CR-TB` | Tobacco |

No agronomic threshold value is invented by the migration.

## 3. Integrity and constraints

- Foreign keys are enforced by SQLite connection setup from M01.
- Deleting a device cascades to its readings, calibrations and threshold row.
- Deleting a calibration keeps readings and sets `calibration_id` to NULL.
- Deleting a user keeps rows and sets the user reference to NULL.
- Duplicate telemetry `(device_id, message_id)` is prevented by the unique
  constraint and reported as `409 replay_detected`.
- All timestamps are stored and returned in UTC.

## 4. Migration, downgrade and backup

- `alembic upgrade head` creates the four tables, indexes and constraints and
  seeds the seven crop profiles.
- `alembic downgrade b8e4f1c2a9d7` drops the four M04 tables and keeps all
  M01/M02 tables and seeds unchanged.
- Re-upgrade succeeds (tested).
- Test: `test_m04_migration_upgrade_downgrade_and_reupgrade` checks the head
  revision `c4d9a7e1f2b3`, the four tables, unchanged 19 permissions / 30
  role-permission mappings, the seven profiles, empty thresholds and required
  indexes.
- Before migrating an existing database, follow the M01 backup procedure in
  `M01_Backup_Restore_Procedure.md` and test restore. Existing backup/restore
  tests still pass.
- No destructive migration or data deletion was run.

## 5. Tables read-only from other modules

M03 `/dashboard/soil-overview` and summary read `soil_readings` and
`soil_calibrations`. M03 writes nothing.
