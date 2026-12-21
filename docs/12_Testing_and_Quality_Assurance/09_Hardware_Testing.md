# Hardware Testing

| Field | Value |
|---|---|
| Document ID | PLAN-QA-09 |
| Title | Hardware Testing |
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

## Hardware testing (planned)

## Prerequisites before any powered test

Hardware inspected and assembled; FT-DOC-29 and FT-DOC-31 complete with real values; continuity and polarity checks pass; E-stop test with meter before energising motors or pump; fuse values match branch current; wheels lifted or rover restrained for the first motor test; clean water and safe drain for pump test.

## Safety tests

| Test | Purpose | Expected result | Status |
|---|---|---|---|
| ST-ESTOP-01 | E-stop cuts power | Motor and pump rails dead; state reported; backend blocks commands | NOT STARTED |
| ST-ESTOP-02 | No auto-resume | After release/reset the rover and pump stay stopped until a new command | NOT STARTED |
| ST-FW-01 | Command validation | Bad, expired or unknown command rejected; no action | NOT STARTED |
| ST-FW-02 | Safe limits | Speed cap, pump max run time, obstacle stop work on device | NOT STARTED |
| ST-FW-03 | Link loss | Device stops within deadman timeout | NOT STARTED |
| ST-FW-04 | Secure boot assessment | Written finding; not claimed until checked | NOT STARTED |
| ST-FW-05 | Enclosure and flashing | Protected electronics; actuators isolated during flashing | NOT STARTED |

## Rules

- Hardware is not purchased. No hardware test can run now.
- Never mark a safety test passed without a recorded hardware test and evidence.
- First tests use low speed, restrained wheels and clean water only.

## Sources and status

- Source: SEC-HW, FT-DOC-10. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
