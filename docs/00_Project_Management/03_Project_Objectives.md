# Project Objectives

| Field | Value |
|---|---|
| Document ID | PLAN-PM-03 |
| Title | Project Objectives |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-03 (DEC-014) |

## Objectives

| ID | Objective | Success measure | Module(s) |
|---|---|---|---|
| OBJ-01 | Monitor soil moisture and pH | Values and history appear for a registered device | M04 |
| OBJ-02 | Monitor air temperature, humidity and rain | Live values and threshold alerts | M05 |
| OBJ-03 | Control rover movement safely | Commands acknowledged; obstacle and timeout stop | M06, M17 |
| OBJ-04 | Show GPS position and track on a map | Marker with accuracy and track on Leaflet | M07 |
| OBJ-05 | Threshold and manual irrigation with limits | Pump starts and stops on rule; never runs dry; stops on timeout | M08, M09 |
| OBJ-06 | Monitor battery and solar; protect battery | Low-battery event stops actuators and raises alert | M10 |
| OBJ-07 | Real-time 3D Digital Twin | Twin follows telemetry, commands, ACK and alerts | M11 |
| OBJ-08 | Identify crop disease from a leaf image | Class, confidence, abstain or limitation text | M19 |
| OBJ-09 | Identify pests from an image with risk level | Detections with confidence or abstain | M20 |
| OBJ-10 | Identify nutrient deficiency from an image | Class with confidence or abstain | M21 |
| OBJ-11 | Recommend fertilizer from soil test data, crop and growth stage | Rejects requests without soil data | M21 |
| OBJ-12 | Provide sourced pest and disease advice | Source and verification shown; no pesticide dose from image | M22 |
| OBJ-13 | One data path for simulated and real telemetry | Same schema for simulator and firmware | M12, M18 |
| OBJ-14 | Complete, traceable documentation | Documents exist, IDs consistent, diagrams match text | — |
| OBJ-15 | Build security into every module | Applicable controls verified with evidence; no open critical or high finding | All |

## Notes

- All objectives are `Approved baseline`. No objective has been verified by test yet.
- OBJ-15 comes from the owner security addendum (BAS-09).

## Sources and status

- Source: FT-DOC-03. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
