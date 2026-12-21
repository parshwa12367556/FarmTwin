# Development Phases

| Field | Value |
|---|---|
| Document ID | PLAN-PM-07 |
| Title | Development Phases |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-01 (DEC-014) |

## Phases (approved order)

| Phase | Name | Main output |
|---|---|---|
| PH-01 | Project Foundation | Documentation, registers, folder structure |
| PH-02 | Frontend Foundation | Next.js shell, routes, layout |
| PH-03 | Database and Backend | `FarmTwin.db` schema, migrations, FastAPI skeleton |
| PH-04 | Auth and Device Management | M01, M02 with tests |
| PH-05 | Sensor Monitoring | M04, M05 with simulator telemetry |
| PH-06 | Robot Control and GPS | M06, M07, simulator safety checks |
| PH-07 | Irrigation and Power | M08, M09, M10 rules and interlocks |
| PH-08 | MQTT/IoT Communication | M12 hardening, WebSocket, integration tests |
| PH-09 | Digital Twin | M11 with simulated data |
| PH-10 | Alerts and Reporting | M13, M14, M15, retention |
| PH-11 | AI Dataset Preparation | Datasets, splits, licences |
| PH-12 | AI Model Training | Colab training and evaluation |
| PH-13 | AI Integration and Real Hardware | AI service integration, hardware bring-up, firmware |
| PH-14 | Final Testing and Delivery | Security audit, final tests, demo, reports |

## Rules

1. Phase order is fixed (BAS-03). No phase starts before the earlier one passes its gate.
2. Security work runs inside each phase (gates G-01..G-08 in `15_Security_and_Privacy/00_SECURITY_FRAMEWORK_BASELINE.md`).
3. Hardware purchase is proposed after PH-09 (DEC-010, pending).
4. Current phase: PH-01 documentation. No code or hardware yet.

## Sources and status

- Source: FT-DOC-01. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
