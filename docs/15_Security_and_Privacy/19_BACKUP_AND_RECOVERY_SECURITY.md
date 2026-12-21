# FarmTwin – Backup and Recovery Security

| Field | Value |
|---|---|
| Document ID | SEC-BKP |
| Title | Backup and Recovery Security |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial plan (security addendum); follows ADR-001 |

## 1. Purpose and status

This document defines what to back up, how to protect and restore it, and how restoration is tested. It follows ADR-001 (`FarmTwin.db`, DBR-07 and DBR-10). **No backup or restore has been done. No test has passed. Status: NOT STARTED.**

## 2. What to back up

| Item | Location (proposed) | Why | Sensitivity |
|---|---|---|---|
| SQLite database | `FarmTwin.db` in the protected data folder | Users, devices, telemetry, commands, alerts, AI results, settings, audit logs | High |
| Database backup copies | Separate protected backup folder | Restore after migration errors or corruption | High |
| Env file | `.env` (backend and AI service) | Secrets and configuration to run again | Secret – store encrypted or in a safe place |
| Broker configuration and password file | Mosquitto config folder | Rebuild broker access | Secret |
| Device secret records | Protected devices table inside DB; per-device config files | Reconnect rover and simulator | Secret |
| Model files and metadata | Protected model folder + registry entries | Rebuild AI service | Internal |
| Uploaded crop images | Protected uploads folder | Keep AI results linked to images | Sensitive |
| Advisory knowledge base | `ai_service` KB folder | Advisory content | Internal |
| Firmware source and config templates | `firmware/` folder, git | Rebuild rover firmware | Internal |
| Documentation | `docs/` folder, git | Project record | Internal |

Not backed up: temporary files, caches, `.next` build output, logs already in SQLite, virtual environments.

## 3. Backup rules

| ID | Rule |
|---|---|
| BK-01 | Take a database copy before every migration, before the demo and at each phase exit. |
| BK-02 | Use the SQLite backup function or a copy made while no writes occur; checkpoint WAL first if a plain copy is used. Never copy only the main file while WAL writes are pending. |
| BK-03 | Backup file name includes date and time in UTC (for example `FarmTwin_2026-12-21T1200Z.db`). |
| BK-04 | Backup copies are kept outside the web-served folders and outside the repository. `.gitignore` excludes database and backup files (pattern to be added in PH-02). |
| BK-05 | Copy permissions allow only the developer account. |
| BK-06 | Keep recent copies; the exact count and period are set in PH-03 and recorded. |
| BK-07 | Secrets are not stored in the same unprotected folder as the database copy; store the env file encrypted or separately. |
| BK-08 | A backup is not trusted until a restore test passed. |

## 4. Restore procedure (proposed, to be tested)

1. Stop the backend so no writes occur.
2. Copy the current broken or suspect database to a separate analysis folder. Do not overwrite it.
3. Copy the chosen backup file into the data folder as `FarmTwin.db`.
4. Remove old `-wal` and `-shm` files that belong to the old database.
5. Start the backend and let migrations report their version.
6. Run SQLite integrity check (`PRAGMA integrity_check`); it must return `ok`.
7. Log in as administrator; check device list, last telemetry time, alert list, AI results and settings.
8. Compare row counts of key tables with the pre-restore or backup record.
9. Record the result with test ID, date, environment, backup file name and evidence path.

## 5. Integrity checks

| Check | Method | Expected |
|---|---|---|
| File integrity | `PRAGMA integrity_check` | `ok` |
| Foreign keys | `PRAGMA foreign_key_check` | No rows returned |
| Migration version | Migration table matches code version | Match |
| Data spot check | Latest telemetry timestamp, device count, user count | Match the backup record |
| App check | Backend starts, login works, history opens | Works |

## 6. Verification

Test: ST-BACKUP-01 (backup and restore). Also ST-DB-03 (file protection), ST-DB-05 (foreign keys), ST-DB-06 (WAL and concurrency). Current status: NOT STARTED.

Test record format: test ID, date and time (UTC), environment, build, backup file name, steps done, result PASS or FAIL, evidence path, tester.

## 7. Threat coverage

| Threat | Answer |
|---|---|
| THR-25 database or backup loss or leak | Protected locations, permissions, git exclusion, tested restore |
| THR-03 secret leak | Secrets not kept with database copies in an open folder |
| THR-18 data change | Integrity check and foreign key check after restore |

## 8. Open items

| Ref | Item |
|---|---|
| FT-DOC-21, 23 | Data folder path and table list (Batch 4) |
| FT-DOC-66 | Installation guide with backup and restore steps (Batch 8) |
| BK-06 | Backup count and period set in PH-03 |
