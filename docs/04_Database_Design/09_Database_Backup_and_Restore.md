# Database Backup and Restore

| Field | Value |
|---|---|
| Document ID | PLAN-DB-09 |
| Title | Database Backup and Restore |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-BKP, ADR-001 (DEC-014) |

## Backup rules (summary)

- Take a copy of `FarmTwin.db` before every migration, before the demo and at each phase exit (DBR-07, DBR-10).
- Use the SQLite backup function or a copy made while no writes occur (checkpoint WAL first).
- Backup names include UTC date and time; copies go outside web-served folders and outside git.
- Permissions allow only the developer account. Secrets are not stored in an open folder with a database copy.
- A backup is trusted only after a restore test passed.

## Restore procedure (proposed)

1. Stop backend. 2. Keep the broken copy for analysis. 3. Copy the chosen backup to the data folder as `FarmTwin.db`. 4. Remove old `-wal` and `-shm` files. 5. Start backend. 6. Run `PRAGMA integrity_check` (must return `ok`) and `PRAGMA foreign_key_check` (no rows). 7. Log in, check devices, history, alerts, settings. 8. Record test result and evidence path.

## Verification

Test ST-BACKUP-01. Current status: NOT STARTED. No backup or restore has been performed.

Full procedure: `15_Security_and_Privacy/19_BACKUP_AND_RECOVERY_SECURITY.md`.

## Sources and status

- Source: SEC-BKP, ADR-001. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
