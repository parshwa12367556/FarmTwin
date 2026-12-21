# Non Functional Requirements

| Field | Value |
|---|---|
| Document ID | PLAN-REQ-04 |
| Title | Non Functional Requirements |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07 (DEC-014) |

## Non-functional requirements index (40 items, NFR-CAT-nn)

| Category | Count | Main targets |
|---|---|---|
| PERF | 6 | Live update target <= 2 s; API p95 <= 500 ms; history <= 3 s; Twin >= 30 fps; AI inference <= 5 s; fits 8 GB RAM. All `To be verified`. |
| SEC | 7 | Salted hashes; short token life; backend role check; per-device broker credentials; input validation; env secrets; upload checks |
| REL | 6 | Data survives restart; offline detection; command timeout stop; backend interlock second layer; UTC times; offline demo works |
| USE | 6 | 360 px and 1366 px widths; source label on every value; command state visible; confidence and limitation visible; plain-English errors; units shown |
| MAINT | 5 | Traceability IDs; code folders map to M01..M22; naming rules; runtime settings; diagrams match text |
| COMP | 5 | Approved stack only; current Chrome/Edge with WebGL; shared simulator/firmware schema; tracked migrations; pinned dependencies |
| DATA | 5 | Telemetry fields incl. source and schema version; invalid data rejected; retention rule; AI result record; calibration record |

## Notes

- All NFR items are proposed design except those derived from approved rules. None is verified.
- Measured targets are recorded only after measurement (no invented numbers).
- Full table: FT-DOC-07, Section 4.

## Sources and status

- Source: FT-DOC-07. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
