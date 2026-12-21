# FarmTwin – Database and Data Security Design

| Field | Value |
|---|---|
| Document ID | SEC-DB |
| Title | Database and Data Security Design |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial design (Stage A, item 10); follows ADR-001 |

## 1. Purpose and status

This is the Stage A design for database and data security. It follows **ADR-001** (`03_System_Architecture/ADR-001-Technology-Stack.md`): SQLite is the only database, single file `FarmTwin.db`, SQLAlchemy ORM. Table design is in FT-DOC-21..23 (Batch 4). **Design only. No database exists. No control is implemented or verified.**

## 2. ADR-001 rules to controls

| Rule | Requirement | Security control | Test |
|---|---|---|---|
| DBR-01 | SQLite only, no other database | SEC-325, SEC-330 | ST-DB-03 |
| DBR-02 | SQLAlchemy for all operations | SEC-325 | ST-DB-01 |
| DBR-03 | Foreign keys, indexes, constraints, transactions | SEC-328, SEC-361 | ST-DB-02, ST-DB-05 |
| DBR-04 | SQLite foreign-key enforcement on | SEC-361 | ST-DB-05 |
| DBR-05 | Concurrency: WAL mode and busy timeout where suitable | SEC-362 | ST-DB-06 |
| DBR-06 | Controlled migration process | SEC-328, SEC-358 | ST-BACKUP-01 |
| DBR-07 | Protect database files and backups | SEC-330, SEC-358 | ST-DB-03, ST-BACKUP-01 |
| DBR-08 | Retention and archival policy for telemetry | SEC-363 | ST-DB-07 |
| DBR-09 | No plain-text passwords | SEC-301 | ST-AUTH-01 |
| DBR-10 | Tested backup restore and integrity | SEC-358 | ST-BACKUP-01 |

## 3. Connection and query rules

| ID | Rule |
|---|---|
| DB-01 | Database file: `FarmTwin.db` in a protected data folder, never inside a web-served folder. |
| DB-02 | On every connection: `PRAGMA foreign_keys=ON`. Application must not rely on the default (off). |
| DB-03 | Journal mode: `PRAGMA journal_mode=WAL` where suitable. Busy timeout value is set, tested and recorded (proposed, not measured). |
| DB-04 | Writes use short transactions. Multi-step state changes (command state, irrigation event, alert state) are one transaction. |
| DB-05 | All queries through SQLAlchemy bound parameters or ORM query builders. No raw SQL string formatting. |
| DB-06 | Schema changes only through tracked migrations; migrations run at backend start or by a documented command. |
| DB-07 | Before any migration, copy the database file and record the copy path. |
| DB-08 | Backups use the SQLite backup function or a copy made while no writes occur (WAL checkpoint first). |
| DB-09 | The database file, WAL and SHM files and backups have restricted filesystem permissions and are not committed to git. |
| DB-10 | Logs and error responses never include the full database path plus user data or secrets. |

## 4. Data integrity and duplicate prevention

| Data | Constraint | Purpose |
|---|---|---|
| Device | Unique `device_id`; not-null name and type | No duplicate device identity (SEC-328) |
| User | Unique username; role check value; password hash not empty | Login integrity |
| Telemetry | Unique (`device_id`, `msg_id`); UTC time not null; `source` in measured or simulated | Duplicate telemetry stored once (SEC-329) |
| Command | Unique `command_id`; state value in allowed list; expiry time | One command record per command; single-use ID |
| ACK | Matched to a command ID; a second ACK does not change a closed command | Duplicate or late ACK ignored |
| Alert | State in open, acknowledged, cleared | Clear alert states |
| Safety log | UTC time not null; append only from services | Audit trail |
| AI result | Model name, version, confidence, abstain flag not null | Honest AI record (SEC-339) |
| Foreign keys | Telemetry, command, alert, AI result reference device; AI result references user | No orphan rows (SEC-361) |
| Indexes | Timestamp indexes on telemetry; device and time on commands and alerts | Query time targets (NFR-PERF-02, NFR-PERF-03) |

SQL for foreign-key enforcement (to be applied in the connection event):

```sql
PRAGMA foreign_keys = ON;
```

## 5. Access control and record ownership

| Rule | Detail | SEC |
|---|---|---|
| Backend only | Only the backend process opens the database. The browser, AI service and firmware never do. | 330 |
| Object checks | Every query for a device-scoped record filters by the user's permitted devices. | 327 |
| Admin actions | User, device and settings tables written only through admin routes. | 304 |
| AI service | Reads nothing from the database. C-AIREST stores AI results. | — |
| Reports and exports | Same permission checks as the source records; include source label. | 327 |
| Audit records | Writable by services; no delete route. | 351, 354 |

## 6. Database protection and backup

| Item | Rule | SEC |
|---|---|---|
| File location | Protected folder outside static paths | 330 |
| Permissions | Only the process user and the developer account can read or write | 330 |
| Git | Database file, journal files and backups excluded by `.gitignore` (currently empty; patterns to be added in PH-02) | 314 |
| Backup timing | Before migrations, before demo, at each phase exit | 358 |
| Backup copies | Kept in a separate protected folder; limited count; older copies archived or removed by policy | 358 |
| Restore test | Restore into a clean folder; run SQLite integrity check; start backend; log in; open history; record result | 358 |
| Integrity check | `PRAGMA integrity_check` returns `ok` on the live copy and on restored copy | 358 |

## 7. Retention and archival

| Data | Proposed rule | Notes |
|---|---|---|
| Raw telemetry | Kept for the demo and evaluation period; archival aggregation (hourly or daily) for long ranges | Policy configurable (SEC-363); values confirmed in PH-10 |
| Commands and ACKs | Kept as long as telemetry history | Needed for safety review |
| Alerts and safety log | Kept; not deleted by retention | Safety evidence |
| AI results and uploaded images | Kept with record; deletion by admin request or policy | Metadata in SQLite; files in protected folder |
| User data | Deleted by administrator request; username removed, logs may keep anonymised event | Privacy design (SEC-PRIV) |
| Deletion rule | No automatic deletion without an export path or explicit confirmation | NFR-DATA-03 |

Proposed retention durations are **not measured or approved** here; they are set in PH-10 with the export path.

## 8. Threat coverage

| Threat | Answer |
|---|---|
| THR-18 SQL injection, IDOR | Parameterized queries, schema validation, object checks |
| THR-10 bad sensor values stored as valid | Ingest validation before store; constraints |
| THR-25 database or backup loss or leak | Protected file location, permissions, backup and restore test |
| THR-05 duplicate telemetry or command | Unique keys and state machine |
| THR-26 secret in logs | No secret logging rule; log review test |

## 9. Verification

Tests: ST-DB-01..07, ST-BACKUP-01, plus ST-API-02 for object checks. Current status: NOT STARTED. Database creation and migration belong to PH-03; security tests run at G-05 and G-08.

## 10. Open items

| Ref | Item |
|---|---|
| FT-DOC-21..23 | Tables, keys, indexes, ER diagram (Batch 4) |
| DBR-05 | Busy timeout value and WAL behavior measured in ST-DB-06 |
| DBR-08 | Retention durations set in PH-10 |
