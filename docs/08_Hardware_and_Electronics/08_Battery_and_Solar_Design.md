# Battery and Solar Design

| Field | Value |
|---|---|
| Document ID | PLAN-HW-08 |
| Title | Battery and Solar Design |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-10 (DEC-014) |

## Power chain (provisional)

Solar panel -> solar charge controller -> 12V battery -> master disconnect -> main fuse -> E-stop -> motor and pump branch fuses -> drivers/pump; buck converters -> 5V and sensor rails -> ESP32 and sensors. Battery voltage is sensed through a divider (<= 3.3V into ESP32).

## Rules

- Fuse on main and each branch; values chosen after measuring motor stall and pump current (HR-11).
- Low-battery threshold stops actuators before battery damage (HR-05).
- E-stop and master disconnect are reachable at all times (HR-12).
- Charge controller must match panel and battery type (OQ-005).
- Power budget check: motors and pump together only if measured budget allows (ASM-009).

## Status

Nothing is purchased. Battery chemistry and capacity (OQ-005), solar rating, converter ratings and fuse values are `To be verified`. Method and checklist are in `09_Power_Budget_and_Calculations.md`.

## Sources and status

- Source: FT-DOC-10. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
