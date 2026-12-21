# Dashboard Design

| Field | Value |
|---|---|
| Document ID | PLAN-UX-06 |
| Title | Dashboard Design |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07, FT-DOC-16 (DEC-014) |

## Main dashboard requirements (M03)

| ID | Requirement |
|---|---|
| FR-M03-01 | Latest soil moisture, soil pH, air temperature, humidity and rain status for the selected device, each with timestamp and source label |
| FR-M03-02 | Device online state, pump state, tank level, battery level and count of open alerts |
| FR-M03-03 | Layout works on desktop and mobile widths, with navigation to every module view |
| FR-M03-04 | Live updates over WebSocket without reload; shows reconnecting state on disconnect |
| FR-M03-05 | State of the most recent command to each device: sent, acknowledged or failed |

## Planned sections

Live sensor panel; device and connection status; pump and tank panel; battery and solar panel; active alerts banner; quick control panel (movement, pump) visible by role; links to Twin, map, history and AI views.

## Rules

- No control can set sensor values or device state.
- Commands pass role, interlock and replay checks on the backend.
- Source labels come from server events. The UI shows stale values as stale.

Status: Proposed design. No UI exists.

## Sources and status

- Source: FT-DOC-07, FT-DOC-16. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
