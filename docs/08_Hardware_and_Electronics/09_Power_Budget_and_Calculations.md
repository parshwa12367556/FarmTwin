# Power Budget and Calculations

| Field | Value |
|---|---|
| Document ID | PLAN-HW-09 |
| Title | Power Budget and Calculations |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-10, SEC-HW (DEC-014) |

## Power budget method (no values yet)

**No electrical value in this project is measured or approved yet.** This file defines the calculation method and required evidence.

| Step | Input needed | Source | Status |
|---|---|---|---|
| 1 | Motor start and stall current per motor | Datasheet and measurement (OQ-006) | To be verified |
| 2 | Pump current at load | Datasheet and measurement | To be verified |
| 3 | ESP32, sensors, drivers, converter quiescent current | Datasheets | To be verified |
| 4 | Battery capacity, chemistry, depth of discharge | OQ-005 | To be verified |
| 5 | Solar panel rating and charge controller limit | OQ-005 | To be verified |
| 6 | Worst-case simultaneous load | Steps 1–3 | To calculate |
| 7 | Fuse rating and wire gauge per branch | Step 6 with margin | To calculate |
| 8 | Run-time estimate per charge | Step 4 and 6 | To calculate |

## Rules

1. Never write a guessed number as a result. Mark it `To be verified` with the test or datasheet that will confirm it.
2. Validate actual current, voltage and thermal ratings before hardware operation (SEC-HW §5).
3. If motors and pump together exceed the battery capability, split the budget or add a supply (ASM-009).
4. Results, when measured, go into `FT-DOC-31` and are copied here with date and instrument.

## Sources and status

- Source: FT-DOC-10, SEC-HW. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
