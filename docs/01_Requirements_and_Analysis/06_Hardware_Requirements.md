# Hardware Requirements

| Field | Value |
|---|---|
| Document ID | PLAN-REQ-06 |
| Title | Hardware Requirements |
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

## Hardware safety and performance requirements (HR-01..HR-12)

| ID | Requirement | Status |
|---|---|---|
| HR-01 | No ESP32 pin receives more than 3.3V; level shifting on 5V signals | Approved baseline |
| HR-02 | Latching E-stop removes actuator power | Approved baseline |
| HR-03 | Master battery disconnect removes all battery power | Approved baseline |
| HR-04 | Fuses protect main, motor and pump branches | Approved baseline |
| HR-05 | Low-battery condition stops actuators before battery damage | Approved baseline |
| HR-06 | Movement stops on obstacle detection | Approved baseline |
| HR-07 | Movement and pump stop on command timeout or link loss | Approved baseline |
| HR-08 | No automatic resume after E-stop | Approved baseline |
| HR-09 | Irrigation tests use clean water only | Approved baseline |
| HR-10 | No pesticide or chemical spray hardware or logic | Approved baseline |
| HR-11 | Wire, fuse and connector ratings cover measured load with margin | To be verified |
| HR-12 | E-stop and disconnect always reachable | Approved baseline |

## Notes

- Hardware is not purchased; all electrical ratings are `To be verified`.
- Architecture: FT-DOC-10. Safety analysis: `15_Security_and_Privacy/13_HARDWARE_AND_PHYSICAL_SAFETY.md`.

## Sources and status

- Source: FT-DOC-10. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
