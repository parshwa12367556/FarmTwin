# ADR-001 – Technology Stack

| Field | Value |
|---|---|
| Document ID | ADR-001 |
| Title | Technology Stack Decision |
| Version | 1.0.0 |
| Status | Approved (database clauses superseded by ADR-002 on 2026-12-30) |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0.0 | 2026-12-21 | Project Owner | Approved baseline: final stack; SQLite as the only database; MongoDB removed |

## 1. Decision

FarmTwin uses the stack in Section 3. **SQLite was the original single-database baseline.** On 2026-12-30, ADR-002 amended the database clause to make **PostgreSQL the active target** while retaining SQLite for legacy data cutover and isolated test fixtures. MongoDB remains excluded.

This decision closes DEC-004 in FT-PM-03 and supersedes the frontend part of the earlier brief baseline (HTML/CSS/JS only).

## 2. Context

- One developer, Windows, 8 GB RAM, offline demo, one rover.
- The data set is small to medium (telemetry every few seconds, one device, demo history).
- A single file database keeps setup, backup and offline work simple.
- The owner changed the frontend to a typed React framework (Next.js) for structure and maintainability.

## 3. Final approved stack

| Layer | Technology | State |
|---|---|---|
| Frontend framework | Next.js | Approved baseline |
| UI library | React.js | Approved baseline |
| Frontend language | TypeScript | Approved baseline |
| Styling | CSS | Approved baseline |
| Backend language | Python | Approved baseline |
| Backend framework | FastAPI | Approved baseline |
| Database | SQLite only | Approved baseline |
| ORM | SQLAlchemy | Approved baseline |
| IoT communication | MQTT + Mosquitto | Approved baseline |
| MQTT client | Paho-MQTT | Approved baseline |
| Digital Twin | Three.js | Approved baseline |
| Charts | Chart.js | Approved baseline |
| GPS mapping | Leaflet | Approved baseline |
| Hardware firmware | ESP32 Arduino framework | Approved baseline |
| AI/ML training | Python + Google Colab | Approved baseline |

Excluded from the approved architecture: MongoDB, PostgreSQL, MySQL, any other database, GraphQL, native mobile apps (see FT-DOC-08 EXC-05).

## 4. Database architecture

**SQLite – single project database: `FarmTwin.db`**

One database technology for all application modules:

| Data group | Stored in SQLite |
|---|---|
| Users and authentication | Yes |
| Robot and device records | Yes |
| Sensor telemetry | Yes |
| GPS history | Yes |
| Irrigation records | Yes |
| Battery and power records | Yes |
| AI predictions and results | Yes |
| Alerts and notifications | Yes |
| Digital Twin state | Yes |
| Audit and security logs | Yes |
| Settings and configurations | Yes |
| Reports and activity history | Yes |

Large files: AI images and model artifacts may be stored as protected files on the filesystem. Their metadata and references are recorded in SQLite. MQTT is a communication system, not a second database.

## 5. Database rules (binding)

| ID | Rule |
|---|---|
| DBR-01 | SQLite is the only database. No MongoDB, PostgreSQL, MySQL or other database. |
| DBR-02 | Use SQLAlchemy for database operations. |
| DBR-03 | Use foreign keys, indexes, constraints and transactions. |
| DBR-04 | Enable SQLite foreign-key enforcement (`PRAGMA foreign_keys=ON`). |
| DBR-05 | Configure concurrency handling, including WAL mode (`PRAGMA journal_mode=WAL`) and a busy timeout where suitable. |
| DBR-06 | Use a controlled migration process to manage schema changes. |
| DBR-07 | Protect database files and backups. |
| DBR-08 | Define retention and archival policies for high-volume sensor telemetry. |
| DBR-09 | Never store passwords in plain text. |
| DBR-10 | Test backup restoration and database integrity. |

DBR-01..DBR-10 must be documented and tested in Batch 4 (FT-DOC-21..23), security files (`09_DATABASE_AND_DATA_SECURITY.md`, SEC-328, SEC-330, SEC-361..363), and tests ST-DB-01..04, ST-DB-05..07, ST-BACKUP-01. Status at this date: documented only, not implemented, not tested.

## 6. Consequences and pending points

| Item | Effect | State |
|---|---|---|
| DEC-004 | Closed. SQLite only. | Approved (ADR-001) |
| Frontend baseline | HTML/CSS/JS replaced by Next.js, React, TypeScript, CSS. Chart.js, Three.js and Leaflet stay. | Approved baseline |
| DEC-008 (frontend serving) | Old options no longer apply. New options: (a) Next.js production build served by a Next.js server on a local port; (b) Next.js static export served by FastAPI. | Pending decision |
| DEC-013 (security tools) | `npm audit` now applies because the frontend has a Node toolchain. | Pending decision |
| 8 GB RAM limit | Next.js development server and FastAPI must fit in memory together. Measure in PH-02/PH-03. | To be verified |
| Offline demo | All frontend packages and libraries are local; no CDN; no runtime internet call. | Proposed design |
| Next.js components C-WEB, C-DT, C-MAP, C-CH | Same responsibilities as in FT-DOC-09; they live inside the Next.js app. | Proposed design |
| Database file name | `FarmTwin.db` (shown as `farmtwin.db` on case-sensitive systems). | Approved baseline |

## 7. Compliance check

| Check | Result |
|---|---|
| Any MongoDB or other database in docs | None, except the exclusion statements in this ADR and FT-PM-03 |
| Database in architecture docs | SQLite only |
| Frontend in architecture docs | Next.js, React, TypeScript, CSS |
| Database documents updated | Pending: FT-DOC-21..23 (Batch 4), not yet written |
| Security register updated | Register is blocked (BLK-01); DBR-01..10 and SEC-361..363 will be included when it is built |
| Installation steps and dependency lists | Pending: FT-DOC-66 (Batch 8) and `requirements.txt` (empty, Batch 4+) |
