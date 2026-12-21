# Testing Strategy

| Field | Value |
|---|---|
| Document ID | PLAN-QA-01 |
| Title | Testing Strategy |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-07, SEC-TEST (DEC-014) |

## Testing strategy

| Test family | ID form | Source | Status |
|---|---|---|---|
| Functional test groups | `TC-<AREA>-nn` | FT-DOC-07 tables (23 groups) | Groups defined; case IDs in Batch 7 |
| Security tests | `ST-<AREA>-nn` | `15_Security_and_Privacy/15_SECURITY_TEST_PLAN.md` (63 tests) | Defined; NOT STARTED |
| Database tests | ST-DB-01..07, ST-BACKUP-01 | security test plan | NOT STARTED |

## Principles

1. Simulator first: full flow is tested before hardware arrives; same schema and topics as firmware.
2. Every test has a defined expected result and a named environment (localhost, simulator, hardware).
3. A passing test needs recorded evidence: test ID, date (UTC), environment, build, result, evidence path.
4. Regression after each fix; failed tests stay visible until fixed and retested.
5. Security tests run at gates G-02..G-08 (see `15_Security_and_Privacy/00_SECURITY_FRAMEWORK_BASELINE.md`).
6. Never invent evidence or mark a test passed without a real run.

## Test groups (from FT-DOC-07)

TC-ADV, TC-AI, TC-ALERT, TC-API, TC-AUTH, TC-CTRL, TC-DASH, TC-DEMO, TC-DEV, TC-ENV, TC-GPS, TC-HIST, TC-INT, TC-IRR, TC-MQTT, TC-PWR, TC-REP, TC-SAFE, TC-SET, TC-SOIL, TC-TWIN, TC-UI, TC-WATER.

## Sources and status

- Source: FT-DOC-07, SEC-TEST. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
