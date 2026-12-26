# FarmTwin Database

Single SQLite database (`FarmTwin.db`) managed via **SQLAlchemy 2.x** and **Alembic** migrations (`ADR-001` / `DBR-01..DBR-10`).

- Foreign keys enforced on every connection (`PRAGMA foreign_keys=ON`).
- WAL journal mode and 5s busy timeout enabled automatically (`backend/app/database/session.py`).
- Database files (`*.db`, `*-wal`, `*-shm`) and `backups/` are excluded from Git via `.gitignore`.
- Never place backups inside web-served folders (`frontend/`, `public/`, `static/`).

## Migration Chain

| Revision | Parent | Scope |
|---|---|---|
| `ef0620edcd78` | `None` | M01 Authentication, RBAC, Sessions, MFA, Password Resets, Audit Log |
| `b8e4f1c2a9d7` | `ef0620edcd78` | M02 Robot and Device Management |
| `c4d9a7e1f2b3` | `b8e4f1c2a9d7` | M04 Soil Monitoring (seeds 7 crop profiles) |
| `d5e1b8f3a2c4` | `c4d9a7e1f2b3` | M05 Environmental Monitoring |
| `e6f2c9a4b7d1` | `d5e1b8f3a2c4` | M06 Robot Movement and Control |
| `f7a3b9c1d2e4` | `e6f2c9a4b7d1` | M07 GPS Tracking and Farm Mapping |
| `a8b4c2d9e1f3` | `f7a3b9c1d2e4` | **Overall Project Schema**: M08–M22 + `backup_records` (seeds broker status, safe retention defaults, non-secret settings) |

## Complete Table Catalog (57 tables)

| Module | Tables |
|---|---|
| M01 Auth & Users | `users`, `roles`, `permissions`, `user_roles`, `role_permissions`, `auth_sessions`, `mfa_credentials`, `password_history`, `password_reset_tokens`, `auth_audit_events` |
| M02 Robots & Devices | `robots`, `robot_user_assignments`, `devices`, `device_credentials`, `robot_device_associations`, `device_heartbeat_history` |
| M04 Soil Monitoring | `soil_crop_profiles`, `soil_calibrations`, `soil_readings`, `soil_thresholds` |
| M05 Environment | `environment_readings`, `environment_thresholds` |
| M06 Movement & Control | `movement_commands`, `robot_control_states`, `movement_safety_events` |
| M07 GPS & Mapping | `farm_boundaries`, `farm_boundary_revisions`, `farm_zones`, `robot_locations`, `sensor_positions` |
| M08 Smart Irrigation | `irrigation_events`, `irrigation_schedules`, `irrigation_settings` |
| M09 Water Tank & Flow | `water_tank_readings`, `water_flow_readings`, `water_thresholds` |
| M10 Battery & Solar | `power_readings`, `power_thresholds` |
| M11 Digital Twin | `digital_twin_states`, `digital_twin_snapshots` |
| M12 IoT & MQTT | `iot_messages`, `iot_broker_status` |
| M13 Alerts & Notifications | `alerts`, `alert_rules`, `notifications` |
| M14 Analytics & Retention | `telemetry_aggregates`, `retention_policies` (`auto_delete_enabled=0` by default) |
| M15 Reports & Export | `report_jobs` |
| M16 Settings | `system_settings`, `user_settings` |
| M17 Safety & Faults | `safety_faults` |
| M19–M22 AI Metadata | `ai_model_registry`, `ai_uploaded_images`, `ai_inference_results`, `ai_advisories` |
| Backup Audit | `backup_records` |
| Alembic | `alembic_version` |

> **AI & media storage rule:** Images and model weights stay in protected filesystem directories outside SQLite; only metadata, paths, and SHA-256 checksums are stored in the database.

## Backup & Restore Runbook

All commands run from `backend/` using `backend/scripts/backup_restore.py` (backed by `app/services/backup_service.py`).

### 1. Create a verified online backup (WAL-safe)

```bash
python scripts/backup_restore.py backup --db FarmTwin.db --dir backups --type manual --notes "Pre-release snapshot"
```

Produces:
- `backups/FarmTwin_<UTC_TIMESTAMP>_<type>_<id>.db`
- `backups/FarmTwin_<UTC_TIMESTAMP>_<type>_<id>.db.manifest.json` (SHA-256, Alembic revision, integrity/FK result, exact row counts for every table)

### 2. Verify a backup

```bash
python scripts/backup_restore.py verify backups/<backup_file>.db
```

Checks SHA-256 against the manifest, `PRAGMA integrity_check == "ok"`, `PRAGMA foreign_key_check` empty, Alembic revision match, and per-table row counts.

### 3. Safe migration (backup → migrate → verify)

```bash
python scripts/backup_restore.py migrate-safe --db FarmTwin.db --dir backups
```

Always takes a verified `pre_migration` backup before running `alembic upgrade head`, then verifies integrity and foreign keys afterward.

### 4. Restore to a separate test database (recommended first)

```bash
python scripts/backup_restore.py restore backups/<backup_file>.db --target restore_test/FarmTwin.db
```

To overwrite an existing database (creates a verified `pre_restore` safety backup first and removes stale `-wal`/`-shm` sidecars):

```bash
python scripts/backup_restore.py restore backups/<backup_file>.db --target FarmTwin.db --overwrite --backup-existing-dir backups
```

### 5. List and prune backups (dry-run by default)

```bash
python scripts/backup_restore.py list --dir backups
python scripts/backup_restore.py prune --dir backups --keep-last 10
python scripts/backup_restore.py prune --dir backups --keep-last 10 --confirm
```
