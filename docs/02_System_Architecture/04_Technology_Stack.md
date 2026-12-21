# Technology Stack

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-04 |
| Title | Technology Stack |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from ADR-001 (DEC-014) |

## Approved stack

| Layer | Technology |
|---|---|
| Frontend framework | Next.js |
| UI library | React.js |
| Frontend language | TypeScript |
| Styling | CSS |
| Backend language | Python |
| Backend framework | FastAPI |
| Database | SQLite only, single file `FarmTwin.db` |
| ORM | SQLAlchemy |
| IoT communication | MQTT + Mosquitto |
| MQTT client | Paho-MQTT |
| Digital Twin | Three.js |
| Charts | Chart.js |
| GPS mapping | Leaflet |
| Hardware firmware | ESP32 Arduino framework |
| AI/ML training | Python + Google Colab |

## Database rules (ADR-001, DBR-01..DBR-10)

SQLite only; SQLAlchemy; foreign keys, indexes, constraints, transactions; enable SQLite foreign keys; WAL mode and busy timeout where suitable; controlled migrations; protect files and backups; retention and archival policy; no plain-text passwords; test backup restore and integrity.

## Excluded

MongoDB, PostgreSQL, MySQL and all other databases; GraphQL; native mobile apps. MQTT is not a database. Large files (AI images, model artifacts) may be on protected filesystem storage with metadata in SQLite.

Detail: `03_System_Architecture/ADR-001-Technology-Stack.md` (Version 1.0.0, Approved).

## Sources and status

- Source: ADR-001. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
