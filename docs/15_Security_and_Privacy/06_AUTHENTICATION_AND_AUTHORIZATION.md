# FarmTwin – Authentication and Authorization Design

| Field | Value |
|---|---|
| Document ID | SEC-AUTH |
| Title | Authentication and Authorization Design |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial design (Stage A, item 8) |

## 1. Purpose and status

This is the Stage A design for login, sessions and permissions (M01, with M02 and M16 privileged actions). **Design only. No code exists. No control is implemented or verified.** All controls start as `NOT STARTED`.

## 2. Login flow

```mermaid
flowchart TD
    S(["User opens login page"]) --> IN["Enter username and password"]
    IN --> RATE{"Too many recent failures?"}
    RATE -->|yes| LOCK["Refuse and show wait time"]
    RATE -->|no| LOOK["Look up user by username"]
    LOOK --> EXISTS{"User exists and enabled?"}
    EXISTS -->|no| GEN["Verify a dummy hash, return generic error"]
    EXISTS -->|yes| VER{"Password hash matches?"}
    GEN --> FAIL["Log failure, count attempt"]
    VER -->|no| FAIL
    VER -->|yes| RESET["Reset failure count"]
    RESET --> ROLE["Create access token with user ID and role"]
    ROLE --> OK["Return token, role and expiry"]
    FAIL --> LIMIT{"Attempt limit reached?"}
    LIMIT -->|yes| LOCKOUT["Lock for a short period, log event"]
    LIMIT -->|no| IN
    LOCKOUT --> E(["End"])
    OK --> E
    LOCK["End"] --> E2(["End"])
```

Figure SEC-AUTH-1: Login and lockout flow. Source: `diagrams/SEC-AUTH_Fig-1.mmd`. Controls: SEC-301, SEC-302, SEC-306, SEC-307.

## 3. Password handling

| Rule | Value / decision | Status |
|---|---|---|
| Hash function | Argon2id or bcrypt (open choice: DEC-012) | Pending decision |
| Salt | Unique per password, created by the hash library | Proposed design |
| Password storage | Only the hash string in SQLite user table | Approved baseline |
| Minimum length | 12 characters, checked at creation, set in config | Proposed design |
| Plain text or reversible form | Never stored, never logged, never sent back | Approved baseline |
| Dummy hash check | Run on unknown user to reduce timing difference | Proposed design |
| Hash parameters | Recorded in the implementation note when first set | To be verified |

## 4. Tokens and sessions

| Item | Design | Status |
|---|---|---|
| Token type | JWT access token with claims: user ID, username, role, issued time, expiry, token ID | Proposed design |
| Access token lifetime | 30 minutes (config `FT_ACCESS_TOKEN_MINUTES`); confirm in tests | To be verified |
| Refresh token | Short-lived refresh token or re-login; choice tied to DEC-007 | Pending decision |
| Browser storage | Access token kept in memory or an HttpOnly cookie; never in URL, localStorage log, or documents | Proposed design |
| Logout | Ends the session; refresh token revoked; session record updated | Proposed design |
| Token reuse after logout | Refused (ST-AUTH-02) | Proposed design |
| Clock skew | Small allowance on expiry check; large skew logged | Proposed design |
| Token signing secret | `FT_SECRET_KEY` from ignored env file; never in repo or frontend | Approved baseline |

## 5. Roles and permissions

Role names per the addendum: farmer/viewer, operator, administrator (DEC-007 final names). A proposed agronomy advisor role reads AI views and advisory only.

| Action | Viewer | Operator | Administrator | Agronomy Advisor |
|---|---|---|---|---|
| View live dashboard, soil, environment, tank, power, Twin, map | Yes | Yes | Yes | Yes |
| View history and export CSV | Yes | Yes | Yes | Yes |
| Move the rover | No | Yes | Yes | No |
| Switch pump on or off | No | Yes | Yes | No |
| Acknowledge or clear alerts | No | Yes | Yes | No |
| Upload image for AI screening | No | Yes | Yes | Yes |
| Enter fertilizer input | No | Yes | Yes | Yes |
| View advisory | Yes | Yes | Yes | Yes |
| Manage users and roles | No | No | Yes | No |
| Register, edit, disable devices | No | No | Yes | No |
| Change settings and thresholds | No | No | Yes | No |
| Change own role | No | No | No | No |

M07 farm boundaries, zones and sensor positions are privileged configuration mutations. They require `settings:manage` (administrator only in the approved roles), so viewer and operator API users cannot create, update, delete or place these records. Read-only map, location history and dashboard access remains governed by `dashboard:view` or `history:view`.

Rules:

1. The backend checks the role on every route and on every WebSocket subscription (SEC-303). A hidden button is not a control.
2. Default is deny. New routes start locked and need a permission entry.
3. All write actions need Operator or Administrator as shown.
4. Privileged actions (user, device, secret, threshold change) need a password re-entry or a short elevation window where practical (SEC-305).
5. Object-level check: the user must have permission for the selected device or record, not only the right role (SEC-327).

## 6. Account protection

| Control | Rule | SEC |
|---|---|---|
| Failed login limit | After a configured count within a time window, delay or lock for a short period; log the event | 306 |
| No default password | No shipped account with a known password. First admin is created by a documented setup step with a strong password | 307 |
| Disabled account | Cannot log in; existing tokens refused on the next check | 304 |
| Role change | Only administrator; logged with old and new role | 304, 351 |
| Password change | Needs the current password; all old sessions end | Proposed design |
| Log content | No password or token in logs | 352 |
| Generic error text | "Invalid username or password" for both wrong user and wrong password | Proposed design |

## 7. Threat coverage

| Threat | How this design answers it |
|---|---|
| THR-01 weak or stolen password | Hash, minimum length, lockout, no default password |
| THR-02 role bypass via API | Backend role check on every route, default deny, object-level check |
| THR-03 token leak | Short expiry, no token in logs or URL, memory or HttpOnly storage |
| THR-04 unauthorized command | Write actions need Operator or above; command service repeats a safety check |

## 8. Verification

Tests: ST-AUTH-01..07 (login, hashing, tokens, role gate, escalation, lockout, no default). Evidence is recorded only after a real run. Current test status: NOT STARTED.

## 9. Open items

| Ref | Item |
|---|---|
| DEC-007 | Final role names and token model (refresh token or re-login) |
| DEC-012 | Argon2id or bcrypt |
| SEC-305 | Will confirm which privileged actions need re-entry |
