# FarmTwin Security Review

## Summary

The overall project verification found two concrete medium-severity authorization gaps in the M08-M22 extended routes. Both findings were fixed and covered with focused security/API regressions.

## Findings

| # | Severity | File | Lines | Vulnerability | Confidence | Status |
|---|----------|------|-------|---------------|------------|--------|
| 1 | 🟡 MEDIUM | backend/app/modules/extended/router.py | 383, 398, 506, 536, 750, 877, 897 | Global reads could expose alerts, faults, IoT, reports, telemetry aggregates, and AI records outside the user's assignment scope. | 9/10 | Fixed |
| 2 | 🟡 MEDIUM | backend/app/modules/extended/router.py | 404, 413, 512, 521 | Alert/fault mutations accepted unverified robot/device IDs or global record IDs. | 9/10 | Fixed |

## Fixes

- Added assignment-aware filtering for alerts, safety faults, IoT messages, telemetry aggregates, AI records, and report jobs.
- Restricted report download and report listing to the owner unless the user is an administrator.
- Restricted AI inference and advisory reads to the requesting user unless the user is an administrator.
- Rejected alert/fault creation that references a robot or device outside the actor's assignments.
- Rejected alert/fault acknowledgement, clearing, and resolution for inaccessible records.
- Added broker-detail filtering for non-administrator users.

## Verification

- Security and extended-module API suites passed: 73 tests.
- Full backend suite passed.
- Migrations verified at Alembic head `a8b4c2d9e1f3`.
- Frontend JavaScript syntax checks passed.
- Backend source compilation passed.
- Frontend HTTP smoke check returned 200.
- Backend OpenAPI HTTP smoke check returned 200.
