# Data Retention and Archival

| Field | Value |
|---|---|
| Document ID | PLAN-DB-08 |
| Title | Data Retention and Archival |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-DB, SEC-363 (DEC-014) |

## Retention and archival rules (ADR-001 DBR-08)

| Data | Proposed rule | Notes |
|---|---|---|
| Raw telemetry | Kept for demo and evaluation; hourly or daily aggregates for long ranges | Policy configurable; durations set in PH-10 |
| Commands and ACKs | Kept as long as telemetry history | Needed for safety review |
| Alerts and safety log | Kept; not deleted by retention | Safety evidence |
| AI results and images | Kept with record; admin deletion on request or policy | Metadata in SQLite; files in protected folder |
| User data | Deleted on administrator request; logs keep anonymised event | Privacy design |
| Deletion rule | No automatic deletion without an export path or explicit confirmation | NFR-DATA-03 |

## Status

Durations and aggregate intervals are **not set or measured** here. They are chosen in PH-10 with the export path and tested by ST-DB-07. Control: SEC-363.

## Sources and status

- Source: SEC-DB, SEC-363. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
