# Acceptance Criteria

| Field | Value |
|---|---|
| Document ID | PLAN-REQ-12 |
| Title | Acceptance Criteria |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-03, FT-DOC-07, SEC-ARCH (DEC-014) |

## Project success criteria (FT-DOC-03, Section 8)

| # | Criterion | Status |
|---|---|---|
| 1 | A registered device (simulator or rover) sends telemetry through MQTT and the dashboard shows it live | Not tested |
| 2 | Commands reach the device and are marked only on ACK | Not tested |
| 3 | Safety rules pass: obstacle stop, timeout stop, low-battery stop, E-stop no auto-resume | Not tested |
| 4 | Digital Twin shows state changes correctly | Not tested |
| 5 | AI results show confidence and abstain, with measured evaluation results from real training runs | Not tested |
| 6 | Documentation set is complete and consistent | In progress |
| 7 | Security: applicable controls verified with evidence; no open critical or high finding; no production deployment without owner approval | Not started |

## Security acceptance criteria (SAC-01..SAC-12)

All 12 are `NOT STARTED`. Summary: every Must control verified or approved not-applicable or accepted with risk; no open critical or high finding; clean secret scan; auth, role and IDOR tests pass; replay tests pass; MQTT ACL tests pass; firmware and E-stop hardware tests pass; upload and AI security tests pass; backup restore tested; regression passed; acceptance report signed; no deployment without explicit authorization.

Full list: `15_Security_and_Privacy/05_SECURITY_ARCHITECTURE.md`, Section 7.

## Rule

A criterion is met only with a named test and recorded evidence. No evidence is invented.

## Sources and status

- Source: FT-DOC-03, FT-DOC-07, SEC-ARCH. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
