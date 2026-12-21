# Motor and Driver Design

| Field | Value |
|---|---|
| Document ID | PLAN-HW-05 |
| Title | Motor and Driver Design |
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

## Motor drive design (template, no values fixed)

| Item | Plan |
|---|---|
| Motors | 4 x 12V geared DC motors on a 4-wheel chassis |
| Drivers | 2 x BTS7960 (two motors per driver, to verify current capacity) |
| Control | PWM speed + direction from ESP32; speed capped in firmware and backend |
| Power | Motor branch from 12V battery through fuse and E-stop path |
| Protection | Fuse per driver branch; flyback protection in driver module; ratings to be verified |

## Safety rules

- E-stop and master disconnect cut motor power in hardware.
- Default at boot: PWM off; no motion from stored state.
- Commands above the speed cap are rejected; obstacle stops motors locally; low battery stops actuators; deadman timeout stops motors.
- No auto-resume after any stop.
- Before first powered test: verify stall and start current (OQ-006), fuse value (HR-04, HR-11), 3.3V logic rule, and lift or restrain the wheels.

All numbers are `To be verified`. Wiring and BOM: Batch 5 documents.

## Sources and status

- Source: FT-DOC-10, SEC-HW. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
