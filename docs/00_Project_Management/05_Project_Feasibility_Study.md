# Project Feasibility Study

| Field | Value |
|---|---|
| Document ID | PLAN-PM-05 |
| Title | Project Feasibility Study |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-05 (DEC-014) |

## Feasibility summary

| Area | Verdict | Basis |
|---|---|---|
| Technical | Feasible | Approved stack: Next.js/React/TypeScript, FastAPI, SQLite only, MQTT/Mosquitto, ESP32, Colab training. Simulator covers the full flow before hardware. |
| Economic | Feasible | Local tools and free Colab; no paid service required. Hardware cost is estimated in FT-DOC-62 (Batch 8), not yet priced. |
| Operational | Feasible | One responsive dashboard; one developer. Offline demo planned. |
| Schedule | Feasible with order | 14 phases in fixed order (PH-01..PH-14). Dates cannot be set until OQ-001 (academic deadlines). |
| Legal and ethical | Conditional | Advisory needs verified sources and licence records; no pesticide dose from image; human review; dataset licences per FT-DOC-37. |

## Limits and risks

- One developer, 8 GB laptop. Next.js development server plus backend memory use is `To be verified`.
- Hardware is not purchased (ASM-003); every rating is `To be verified`.
- AI accuracy is not claimed. Results appear only after real training and evaluation.
- Full risk list is in FT-DOC-05 and the risk register (Batch 8).

## Sources and status

- Source: FT-DOC-05. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
