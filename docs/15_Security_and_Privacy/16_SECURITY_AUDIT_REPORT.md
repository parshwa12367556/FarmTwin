# FarmTwin – Security Audit Report

| Field | Value |
|---|---|
| Document ID | SEC-AUDIT |
| Title | Security Audit Report |
| Version | 0.1.0 |
| Status | Draft – not started |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Created empty report template; no audit has been performed |

## 1. Current status

**No security audit has been performed. No code exists. This report holds no findings and no results.** It is a template. Sections are filled only after a real audit, with dates, environment, build, commands and evidence paths.

## 2. Audit scope planned

| Stage | Gate | Scope | When |
|---|---|---|---|
| Module audit | Stage C / G-02..G-07 | Auth boundaries, API validation, DB access, MQTT ACL, firmware safety, AI uploads, Twin state | End of each module |
| Pre-release audit | Stage D / G-08 | Full control review, app and API testing, DB review, MQTT and device tests, firmware review, AI data review, Twin review, hardware safety, scans, restore test, regression | PH-14 |
| Independent review | Stage D | Review by a second person or the project owner against the register | PH-14 |

## 3. Audit method

1. Open `03_SECURITY_CONTROL_REGISTER.csv` (blocked until the 300-item checklist arrives).
2. For each applicable control, check status and evidence reference.
3. Run the tests in `15_SECURITY_TEST_PLAN.md` for the gate.
4. Run selected tools per `05_SECURITY_ARCHITECTURE.md`, Section 6.
5. Record each gap, failed test or observation in `17_VULNERABILITY_REGISTER.md`.
6. Update the control register status only with real evidence.
7. Produce the result tables below.

## 4. Results – not run

| Gate | Date | Environment | Build / commit | Tests run | Pass | Fail | Open findings | Result |
|---|---|---|---|---|---|---|---|---|
| G-02 | Not run | — | — | 0 | 0 | 0 | 0 | NOT STARTED |
| G-03 | Not run | — | — | 0 | 0 | 0 | 0 | NOT STARTED |
| G-04 | Not run | — | — | 0 | 0 | 0 | 0 | NOT STARTED |
| G-05 | Not run | — | — | 0 | 0 | 0 | 0 | NOT STARTED |
| G-06 | Not run | — | — | 0 | 0 | 0 | 0 | NOT STARTED |
| G-07 | Not run | — | — | 0 | 0 | 0 | 0 | NOT STARTED |
| G-08 | Not run | — | — | 0 | 0 | 0 | 0 | NOT STARTED |

## 5. Control review summary – not started

| Area | Controls | Verified pass | Not started | Not applicable | Open findings |
|---|---|---|---|---|---|
| Baseline SEC-001..SEC-300 | 300 (not mapped) | 0 | 0 | 0 | 0 |
| Auth | SEC-301..307 | 0 | 7 | 0 | 0 |
| MQTT | SEC-308..316 | 0 | 9 | 0 | 0 |
| ESP32 and hardware | SEC-317..324 | 0 | 8 | 0 | 0 |
| DB, API, WS | SEC-325..334 | 0 | 10 | 0 | 0 |
| AI | SEC-335..341 | 0 | 7 | 0 | 0 |
| Twin | SEC-342..345 | 0 | 4 | 0 | 0 |
| Privacy | SEC-346..350 | 0 | 5 | 0 | 0 |
| Logging | SEC-351..354 | 0 | 4 | 0 | 0 |
| Process and tools | SEC-355..363 | 0 | 9 | 0 | 0 |

These counts are totals of planned controls, not results. The baseline rows stay 0 until the checklist text arrives (BLK-01).

## 6. Sign-off – pending

| Role | Name | Decision | Date |
|---|---|---|---|
| Developer (auditor) | — | Pending | — |
| Project Owner | — | Pending | — |

No acceptance statement is made in this version.
