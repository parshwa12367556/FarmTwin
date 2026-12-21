# Digital Twin Requirements

| Field | Value |
|---|---|
| Document ID | PLAN-REQ-09 |
| Title | Digital Twin Requirements |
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

## Digital Twin functional requirements (FR-M11)

| ID | Requirement |
|---|---|
| FR-M11-01 | Three.js model with chassis, four wheels, solar panel, sensor positions, water tank, pump indicator, battery indicator and GPS marker where supported |
| FR-M11-02 | Twin updates movement (idle, moving, stopped) and pump state from live events; wheel rotation is visual only, not odometry |
| FR-M11-03 | Twin shows battery, solar, alert and fault state with distinct indicators |
| FR-M11-04 | Twin labels measured or simulated data, and whether movement state comes from a command, a confirmation or a GPS fix |
| FR-M11-05 | Twin shows sensor telemetry for the selected device; keeps the last value marked stale when offline |
| FR-M11-06 | Twin updates within the target delay; measured delay recorded in FT-DOC-55 |

## Rules

- The Twin is a state mirror with labels. It never computes a position.
- No dashboard control can set a sensor value or device state.
- Security design: `15_Security_and_Privacy/12_DIGITAL_TWIN_SECURITY.md`.
- All items are `Approved baseline` or `Proposed design`; none is implemented or tested.

## Sources and status

- Source: FT-DOC-07. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
