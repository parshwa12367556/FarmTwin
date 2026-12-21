# API Standards

| Field | Value |
|---|---|
| Document ID | PLAN-API-03 |
| Title | API Standards |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-API (DEC-014) |

## API standards

| ID | Rule |
|---|---|
| API-01 | Authenticate every route except login and health; missing or bad token gives 401 |
| API-02 | Check role and object permission on the backend for every route; default deny |
| API-03 | Validate input with backend schemas (type, length, range, enum); bad input gives 422/400 and no state change |
| API-04 | Bound parameters only via SQLAlchemy; no raw SQL strings |
| API-05 | Generic error body; no stack trace, path, SQL, secret or internal ID |
| API-06 | CORS restricted to the dashboard origin; no wildcard with credentials |
| API-07 | Request size limits; tighter limits on login and upload |
| API-08 | Rate limits on login, upload, command and AI routes; 429 when exceeded |
| API-09 | No route writes sensor values or device state from user input |
| API-10 | Uploads pass the AI upload pipeline checklist |
| API-11 | Command routes pass role, interlock and replay checks before publish |
| API-12 | Security events logged: login, lockout, role change, device change, interlock refusal, settings change |

Numeric limits (size, rate, lockout) are set in configuration and recorded after tests, not guessed here. Detailed endpoint list: `04_API_Endpoint_Documentation.md` (to write in Batch 4).

## Sources and status

- Source: SEC-API. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
