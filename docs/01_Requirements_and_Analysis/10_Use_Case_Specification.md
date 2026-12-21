# Use Case Specification

| Field | Value |
|---|---|
| Document ID | PLAN-REQ-10 |
| Title | Use Case Specification |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-16 (DEC-014) |

## Use case catalogue (UC-01..UC-23)

| UC | Name | Main actor | Module |
|---|---|---|---|
| UC-01 | Log in | All human actors | M01 |
| UC-02 | Manage users | Administrator | M01 |
| UC-03 | Manage devices | Administrator | M02 |
| UC-04 | View main dashboard | Viewer | M03 |
| UC-05 | View soil monitoring | Viewer | M04 |
| UC-06 | View environment monitoring | Viewer | M05 |
| UC-07 | Control rover movement | Operator | M06 |
| UC-08 | View GPS map and track | Viewer | M07 |
| UC-09 | Configure irrigation | Administrator | M08, M16 |
| UC-10 | Switch pump on or off | Operator | M08 |
| UC-11 | View tank and flow | Viewer | M09 |
| UC-12 | View battery and solar | Viewer | M10 |
| UC-13 | View Digital Twin | Viewer | M11 |
| UC-14 | Screen crop disease from image | Operator | M19 |
| UC-15 | Screen pest from image | Operator | M20 |
| UC-16 | Screen nutrient deficiency | Operator | M21 |
| UC-17 | Get fertilizer recommendation | Operator | M21 |
| UC-18 | View pest and disease advisory | Viewer | M22 |
| UC-19 | Manage alerts | Operator | M13 |
| UC-20 | View history and export data | Viewer | M14, M15 |
| UC-21 | Configure settings | Administrator | M16 |
| UC-22 | View safety state and faults | Viewer, Device | M17 |
| UC-23 | Run simulator test flow | Administrator | M18 |

## Notes

- Relations: UC-07 and UC-10 include UC-22; UC-14/15/16 include UC-18; UC-16 includes UC-17; UC-19 extends UC-22.
- Detailed flows for UC-07, UC-14, UC-17 and UC-22 are in FT-DOC-16, Section 6.

## Sources and status

- Source: FT-DOC-16. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
