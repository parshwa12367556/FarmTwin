# User Requirements

| Field | Value |
|---|---|
| Document ID | PLAN-REQ-02 |
| Title | User Requirements |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-06 (DEC-014) |

## User and stakeholder requirements index

The full definitions are SR-01..SR-24 in FT-DOC-06. All 24 items are defined and all 24 are covered by at least one FR or NFR in FT-DOC-07, Section 5.

| Group | Main SR items | Covered by |
|---|---|---|
| Sensing and display | SR-01 soil and air values; SR-02 tank and pump state; SR-06 battery and solar; SR-17 mobile layout | M03, M04, M05, M09, M10 |
| Control and safety | SR-03 commands and ACK; SR-04 obstacle and link-loss stop; SR-05 E-stop and no auto-resume | M06, M08, M17 |
| Location and Twin | SR-07 GPS map with accuracy; SR-08 Digital Twin; SR-23 demo flow | M07, M11, M18 |
| AI and advisory | SR-09 disease; SR-10 pest; SR-11 deficiency; SR-12 soil data required for fertilizer; SR-13 sourced advice; SR-14 no diagnosis claim; SR-15 no pesticide dose from image | M19..M22 |
| Data and platform | SR-16 history and export; SR-18 traceability; SR-19 measured vs simulated and command state; SR-20 8 GB local; SR-21 shared schema; SR-22 safety log; SR-24 naming rules | All |

## Notes

- Each SR is `Approved baseline` as recorded in FT-DOC-06.
- Use case catalogue: `10_Use_Case_Specification.md` in this folder.

## Sources and status

- Source: FT-DOC-06. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
