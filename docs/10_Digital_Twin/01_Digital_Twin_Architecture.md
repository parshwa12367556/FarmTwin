# Digital Twin Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-TW-01 |
| Title | Digital Twin Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-09, FT-DOC-11, SEC-TWIN (DEC-014) |

## Digital Twin architecture

- View: Three.js scene in the Next.js app (C-DT): chassis, four wheels, solar panel, sensor positions, water tank, pump indicator, battery indicator, GPS marker where supported (FR-M11-01).
- Input: server state only. Events arrive over the authenticated WebSocket from C-STATE; movement and pump state come from command/ACK and reported device state (FR-M11-02).
- Labels: measured or simulated; command, ACK or GPS source; stale values marked when offline (FR-M11-04, FR-M11-05).
- Security: no client can set a sensor value or device state; no MQTT or AI call from the browser; simulator and rover have separate identities (SEC-TWIN).
- Latest snapshot state is stored in SQLite (`FarmTwin.db`) with the device record; it is a cache of reported state.
- Wheel rotation in the 3D view is visual only and never used as odometry.
- Target frame rate and update delay are `To be verified` (NFR-PERF-04, NFR-PERF-01, FR-M11-06).

No Twin code exists. Test plan: FT-DOC-55 (Batch 7).

## Sources and status

- Source: FT-DOC-09, FT-DOC-11, SEC-TWIN. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
