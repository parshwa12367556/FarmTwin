# Fault and Status Visualization

| Field | Value |
|---|---|
| Document ID | PLAN-TW-09 |
| Title | Fault and Status Visualization |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07, SEC-TWIN (DEC-014) |

## Fault, safety and status indicators

| Indicator | Source | State shown | Rule |
|---|---|---|---|
| Device online/offline | Device status and heartbeat timeout | Online, offline, last seen | Offline disables controls; values marked stale |
| Emergency stop | `estop_active` / `estop_reset` events | Active, cleared | Active shows red banner; no auto-resume |
| Fault active | Device fault events | Fault code with plain explanation | Stored in fault list and safety log |
| Movement state | Command state and device report | idle, moving, stopped, stopped_safety | `sent` is not shown as moving |
| Pump state | Device report and command state | on, off, blocked | Blocked shows reason (tank low, E-stop, offline) |
| Battery low | Low-battery event/level | warning, critical | Critical blocks actuators |
| Tank low | Tank level | normal, low | Low raises alert and blocks pump |

## Rules

- Fault codes come with a short plain-English explanation (FR-M17-03).
- Fault and safety events are stored with UTC time (FR-M17-06, SEC-354).
- Alert and safety text is escaped in the UI (SEC-336).
- Distinct visual signal per state; colour is not the only signal.

Status: Proposed design. No UI exists.

## Sources and status

- Source: FT-DOC-07, SEC-TWIN. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
