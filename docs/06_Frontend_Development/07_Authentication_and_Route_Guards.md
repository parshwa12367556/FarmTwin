# Authentication and Route Guards

| Field | Value |
|---|---|
| Document ID | PLAN-FE-07 |
| Title | Authentication and Route Guards |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-AUTH, FT-DOC-16 (DEC-014) |

## Login and route guards

| Action | Viewer | Operator | Administrator | Advisor |
|---|---|---|---|---|
| View live views, Twin, map | Yes | Yes | Yes | Yes |
| View history and export | Yes | Yes | Yes | Yes |
| Move rover; switch pump | No | Yes | Yes | No |
| Acknowledge or clear alerts | No | Yes | Yes | No |
| Upload AI image; enter fertilizer input | No | Yes | Yes | Yes |
| Manage users, devices, settings | No | No | Yes | No |

## Rules

1. Route guards hide controls the role cannot use. The backend check is the real control; hiding is never enough.
2. The access token is kept in memory or an HttpOnly cookie, never in URLs or logs.
3. Logout ends the session; expired token sends the user to login.
4. A viewer sees disabled controls with a short reason.
5. A user cannot change their own role.

Hashing, token lifetime and lockout: `15_Security_and_Privacy/06_AUTHENTICATION_AND_AUTHORIZATION.md`. Role name final choice: DEC-007 (pending).

## Sources and status

- Source: SEC-AUTH, FT-DOC-16. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
