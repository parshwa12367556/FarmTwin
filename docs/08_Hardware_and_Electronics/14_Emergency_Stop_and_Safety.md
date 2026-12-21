# Emergency Stop and Safety

| Field | Value |
|---|---|
| Document ID | PLAN-HW-14 |
| Title | Emergency Stop and Safety |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-HW, FT-DOC-10 (DEC-014) |

## Safety chain

| Layer | Controls | Works without network? |
|---|---|---|
| L1 Physical | Latching E-stop cuts actuator power; master disconnect; fuses; wire and connector ratings | Yes |
| L2 Firmware | Command validation, speed cap, pump max run time, obstacle stop, low-battery stop, tank-empty block, deadman timeout, default-off outputs, no auto-resume | Yes |
| L3 Backend | Role check, interlock checks before publish, timeout stop, offline block, alert and safety log | No (second check) |
| L4 Presentation | E-stop and fault state visible; controls disabled while unsafe | No |

## Safety requirements (HR-01..HR-12)

No voltage above 3.3V on ESP32 pins; latching E-stop cuts actuator power; master disconnect; branch fuses; low-battery stop; obstacle stop; timeout/link-loss stop; no auto-resume; clean water only; no chemical spray; ratings cover load with margin (To be verified); E-stop and disconnect always reachable.

## Safe test prerequisites

Hardware inspected and assembled; FT-DOC-29 and FT-DOC-31 complete with real values; polarity and continuity checks; E-stop test with meter before energising motors or pump; fuse values match branch current; wheels lifted or rover restrained for first motor test; clean water and safe drain path for pump test.

## Verification

ST-ESTOP-01 (E-stop cuts power), ST-ESTOP-02 (no auto-resume), ST-FW-01..05. All statuses: NOT STARTED. E-stop wiring method: OQ-007 (pending).

## Sources and status

- Source: SEC-HW, FT-DOC-10. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
