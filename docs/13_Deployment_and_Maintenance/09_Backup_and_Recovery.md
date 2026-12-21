# Backup and Recovery

| Field | Value |
|---|---|
| Document ID | PLAN-DEP-09 |
| Title | Backup and Recovery |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-BKP (DEC-014) |

## Backup and recovery (short guide)

## What to back up

`FarmTwin.db`; database backup copies; env files (secret storage); broker config and password file; model files and registry; uploaded images; knowledge base; firmware source; docs.

## Rules

1. Copy the database before every migration, before the demo and at each phase exit.
2. Use the SQLite backup function or a copy made while no writes occur; checkpoint WAL first.
3. Backups use UTC names, live outside web-served folders and git, with restricted permissions.
4. A backup is trusted only after a restore test passed.

## Restore

Stop backend -> keep broken copy -> copy backup to `FarmTwin.db` -> remove old `-wal`/`-shm` -> start backend -> `PRAGMA integrity_check` = `ok` -> `PRAGMA foreign_key_check` empty -> login and check data -> record evidence.

Test ST-BACKUP-01. Current status: NOT STARTED. Full plan: `15_Security_and_Privacy/19_BACKUP_AND_RECOVERY_SECURITY.md`.

## Sources and status

- Source: SEC-BKP. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
