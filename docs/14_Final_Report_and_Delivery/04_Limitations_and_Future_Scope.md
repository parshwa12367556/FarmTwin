# Limitations and Future Scope

| Field | Value |
|---|---|
| Document ID | PLAN-FIN-04 |
| Title | Limitations and Future Scope |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-08, FT-DOC-07 (DEC-014) |

## Current limitations (by scope and design)

| Limit | Reason |
|---|---|
| No autonomous navigation or path planning | Operator commands with obstacle stop and timeout stop only |
| No wheel odometry or precise position | Movement state from command/ACK; position from GPS only with accuracy |
| No automatic chemical spraying or fertilizer injection | Safety rule; advisory is text only |
| No pesticide dose from image | Human verification and label compliance required |
| AI is a screening aid | Confidence, abstain and limitation text; never confirmed diagnosis |
| No chemical or water-quality treatment | Clean water only |
| One rover | Device ID field allows more later, but fleet management is out of scope |
| No RTK precision | NEO-6M standard GPS |
| No OTA firmware update | USB flashing with actuators isolated |
| No cloud requirement, no live video, no native app, no weather forecast | Not in approved scope |
| Local-first demo | Offline demo planned; no production deployment without approval |

## Deferred items (DEF-01..DEF-08 in FT-DOC-08)

Regional-language interface; more crops; PDF summary report (Could); cloud deployment; larger rover with more sensors or camera; chemical advisory plans; wind or light sensors; wheel encoders.

## Not yet measured

No accuracy, performance, power or hardware ratings are claimed. Results are added only after real tests (FT-DOC-54, FT-DOC-55, FT-DOC-64).

## Sources and status

- Source: FT-DOC-08, FT-DOC-07. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
