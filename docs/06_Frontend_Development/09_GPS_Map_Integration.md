# GPS Map Integration

| Field | Value |
|---|---|
| Document ID | PLAN-FE-09 |
| Title | GPS Map Integration |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07, FT-DOC-12 (DEC-014) |

## Map integration (Leaflet, module M07)

| Requirement | Rule |
|---|---|
| FR-M07-02 | Show device position with marker and accuracy circle |
| FR-M07-03 | Draw the recorded track for a selected time range |
| FR-M07-04 | Drop or flag GPS reports without a valid fix; do not plot |
| FR-M07-05 | Label GPS position as measured; never show estimated movement as a GPS position |
| NFR-REL-06 | Map works offline for the demo: cached local tiles, no external tile call |

## Rules

- The map reads position history from REST; live updates arrive through WebSocket store events.
- A command or ACK is not a position. Only a GPS report draws a point.
- GPS track and farm location are sensitive: view access follows role and device permission (SEC-347).
- Accuracy circle scales with reported accuracy; no precision claim beyond the receiver.
- Status: Proposed design. No map code exists; map tiles are not cached yet.

## Sources and status

- Source: FT-DOC-07, FT-DOC-12. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
