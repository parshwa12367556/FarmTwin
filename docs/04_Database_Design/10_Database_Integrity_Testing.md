# Database Integrity Testing

| Field | Value |
|---|---|
| Document ID | PLAN-DB-10 |
| Title | Database Integrity Testing |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-DB, SEC-TEST (DEC-014) |

## Database tests (from `15_Security_and_Privacy/15_SECURITY_TEST_PLAN.md`)

| Test | Purpose | Expected result | Status |
|---|---|---|---|
| ST-DB-01 | Query safety | All queries use bound parameters; no raw SQL with user input | NOT STARTED |
| ST-DB-02 | Constraints | Duplicate device, duplicate `command_id`, orphan FK rejected | NOT STARTED |
| ST-DB-03 | File protection | DB file and backups not reachable by HTTP; restricted permissions | NOT STARTED |
| ST-DB-04 | Log integrity and time | Safety events stored with UTC time; not editable from dashboard | NOT STARTED |
| ST-DB-05 | Foreign keys and transactions | `PRAGMA foreign_keys` is ON; orphan insert refused; failed transaction rolls back fully | NOT STARTED |
| ST-DB-06 | Concurrency | Ingest + API reads/writes with WAL and busy timeout: no lock error, no lost or duplicate records | NOT STARTED |
| ST-DB-07 | Retention and archival | Rule applies; deletion needs export or confirmation; archived count matches removed count | NOT STARTED |
| ST-BACKUP-01 | Backup and restore | Restored data matches; app runs; integrity check `ok` | NOT STARTED |

Run at gates G-05 and G-08. Evidence format: `15_Security_and_Privacy/15_SECURITY_TEST_PLAN.md`, Section 3. No database exists yet.

## Sources and status

- Source: SEC-DB, SEC-TEST. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
