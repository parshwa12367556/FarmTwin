# UI UX Guidelines

| Field | Value |
|---|---|
| Document ID | PLAN-UX-01 |
| Title | UI UX Guidelines |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07, FT-DOC-11 (DEC-014) |

## UI/UX rules

1. Show the timestamp and source label (measured or simulated) on every live value.
2. Show units on every sensor value.
3. Show command state from the server event: sent, acknowledged, failed, stopped by safety rule.
4. Disable or warn on controls when the device is offline, E-stop is active, or the role is viewer.
5. AI results always show confidence, abstain state and limitation text. Never say confirmed diagnosis.
6. Errors state the cause and the next action in plain English.
7. One shared frontend store feeds the dashboard, Twin and map, so values agree.
8. No third-party tracker, external font or CDN call. Assets are local.
9. Use the approved frontend stack (Next.js, React, TypeScript, CSS) per ADR-001.
10. Use case and role access: see `06_Frontend_Development/07_Authentication_and_Route_Guards.md`.

## Accessibility basics (proposed)

Colour is not the only signal (pair colour with text or icon); controls reachable by keyboard where practical; readable contrast. Full accessibility requirements stay for a later review in `08_Accessibility_Requirements.md`.

## Status

Proposed design. No UI exists. Screens have not been viewed or tested.

## Sources and status

- Source: FT-DOC-07, FT-DOC-11. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
