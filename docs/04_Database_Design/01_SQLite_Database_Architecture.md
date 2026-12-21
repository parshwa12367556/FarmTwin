# SQLite Database Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-DB-01 |
| Title | SQLite Database Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from ADR-001, SEC-DB (DEC-014) |

## Database architecture

- Engine: SQLite only. Single project database: `FarmTwin.db`. MongoDB, PostgreSQL, MySQL and others are excluded (ADR-001).
- ORM: SQLAlchemy. No raw SQL built from strings.
- SQLite pragmas: `PRAGMA foreign_keys=ON` on every connection; WAL journal mode and busy timeout where suitable (value to be set and tested).
- One backend process owns the database. The browser, AI service and firmware never open it.
- Large files (AI images, model artifacts) live in protected folders; their metadata and references are in SQLite. MQTT is not a database.

## Data groups stored in `FarmTwin.db`

Users and authentication; robot and device records; sensor telemetry; GPS history; irrigation records; battery and power records; AI predictions and results; alerts and notifications; Digital Twin state; audit and security logs; settings and configurations; reports and activity history.

## Rules (ADR-001 DBR-01..DBR-10)

| Rule | Requirement |
|---|---|
| DBR-01 | SQLite only |
| DBR-02 | SQLAlchemy for all operations |
| DBR-03 | Foreign keys, indexes, constraints, transactions |
| DBR-04 | Enable SQLite foreign-key enforcement |
| DBR-05 | WAL mode and busy timeout where suitable |
| DBR-06 | Controlled migrations |
| DBR-07 | Protect database files and backups |
| DBR-08 | Retention and archival policy for telemetry |
| DBR-09 | No plain-text passwords |
| DBR-10 | Tested backup restore and database integrity |

Details: `03_System_Architecture/ADR-001-Technology-Stack.md`; security design `15_Security_and_Privacy/09_DATABASE_AND_DATA_SECURITY.md`. Status: design only; database does not exist yet.

## Sources and status

- Source: ADR-001, SEC-DB. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
