# Test Plan

| Field | Value |
|---|---|
| Document ID | PLAN-QA-02 |
| Title | Test Plan |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07, SEC-BASE (DEC-014) |

## Verification gates and tests

| Gate | Phase | Security tests | Functional focus | Status |
|---|---|---|---|---|
| G-02 | PH-04 | ST-AUTH-01..07, ST-API-01, ST-SECRET-01, ST-SAST-01, ST-DEP-01 | M01, M02 | NOT STARTED |
| G-03 | PH-05, PH-06 | ST-API-02..04, ST-REPLAY-01..02, ST-RATE-01, ST-MQTT-04, ST-MQTT-06, ST-FW-01..03 (simulator) | M04..M07, M12 | NOT STARTED |
| G-04 | PH-07, PH-08 | ST-MQTT-01..03, ST-MQTT-05, ST-MQTT-07..09, ST-API-05, ST-API-07 | M08..M10, M12 | NOT STARTED |
| G-05 | PH-09, PH-10 | ST-API-06, ST-API-08, ST-DB-01..07, ST-PRIV-01/02/04/05 | M11, M13..M16 | NOT STARTED |
| G-06 | PH-11, PH-12 | ST-AI-01..02, ST-SECRET-02 | Datasets, training | NOT STARTED |
| G-07 | PH-13 | ST-FW-04..05, ST-ESTOP-01..02, ST-AI-03..04, ST-UPLOAD-01..03, ST-PRIV-03 | AI integration, hardware | NOT STARTED |
| G-08 | PH-14 | Remaining tests, backup, regression, acceptance | Full system | NOT STARTED |

Functional test cases (`TC-...`) are defined in Batch 7. Evidence record format: `15_Security_and_Privacy/15_SECURITY_TEST_PLAN.md`, Section 3. No test has run.

## Sources and status

- Source: FT-DOC-07, SEC-BASE. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
