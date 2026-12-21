# Responsive Design

| Field | Value |
|---|---|
| Document ID | PLAN-UX-07 |
| Title | Responsive Design |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07 (DEC-014) |

## Responsive rules

| Item | Rule | Source |
|---|---|---|
| Widths | Usable at 360 px phone width and 1366 px laptop width | NFR-USE-01 |
| Layout | Mobile: stacked panels with a menu; desktop: side navigation with multi-column panels | FR-M03-03 |
| Charts | Charts resize with the container; touch-friendly tooltips where practical | FR-M04-02, FR-M14-01 |
| Map | Leaflet map usable by touch; accuracy circle visible on small screens | FR-M07-02 |
| Twin | Three.js canvas fills its panel; low-poly model for phone frame rate; measure on target laptop first | NFR-PERF-04 |
| Controls | Movement and pump controls large enough for touch; unsafe states disabled with a visible reason | NFR-USE-03 |

## Notes

- No screen has been viewed or tested yet. Width checks need manual review at both widths.
- Browser target: current Chrome or Edge with WebGL (NFR-COMP-02).

## Sources and status

- Source: FT-DOC-07. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
