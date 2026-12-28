# M01 – Technical Decision Record

| Field | Value |
|---|---|
| Document ID | TD-M01 |
| Title | M01 Authentication and User Management Technical Decisions |
| Version | 1.1.0 |
| Status | Reviewed – owner decision pending for DEC-007 and DEC-012 |
| Date | 2026-12-23 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin backend – M01 |

## 1. Purpose

This record documents the technical choices used to implement M01 where the
Decision Register still shows `Pending decision` (DEC-007, DEC-012) and where
the approved requirements leave a choice open (Alembic, MFA, reset delivery).
No approved requirement is changed. These choices match the recommendations in
BE-001 and SEC-AUTH. The owner must approve or replace them in FT-PM-03.

Version 1.1.0 adds the formal review of DEC-007 and DEC-012 and records the
security verification changes from the final M01 verification. The register
file FT-PM-03 was not edited: DEC-007 and DEC-012 stay formally pending until
the owner records a decision.

## 2. Decisions

| ID | Topic | Decision | Basis | Open register item |
|---|---|---|---|---|
| TD-M01-01 | Password hash | Argon2id through `argon2-cffi` 23.1.0. Parameters: time_cost=3, memory_cost=65536 KiB, parallelism=4, hash_len=32, salt_len=16, unique salt per password. No custom hashing. | FR-M01-01, SEC-301, DBR-09, BE-001 recommendation | DEC-012 |
| TD-M01-02 | Token model | JWT access token (HS256, 30 minutes default, claims sub/username/role/sid/jti/type/iss/aud/iat/exp) plus opaque random refresh token stored only as HMAC-SHA-256 in `auth_sessions`. Legacy SHA-256 records remain readable once and are migrated on refresh. Refresh rotates the token; reuse of an old refresh token fails. Refresh rotation is an atomic conditional update. | FR-M01-02/03, NFR-SEC-02, SEC-302, BE-001 recommendation | DEC-007 |
| TD-M01-03 | Roles | Exactly three system roles: administrator, operator, viewer (FR-M01-02). No agronomy advisor role is created. Custom role creation is disabled by default (`FT_ALLOW_CUSTOM_ROLES=false`). | FR-M01-02, SEC-AUTH addendum | DEC-007 |
| TD-M01-04 | Migrations | Alembic with one version-controlled migration (`ef0620edcd78`). It creates all M01 tables, seeds roles/permissions and adds append-only audit triggers. No user account or password is seeded. | DBR-06, SEC-358, BE-001 ACF-10 | Not named in ADR-001 |
| TD-M01-05 | MFA | TOTP (RFC 6238) through `pyotp`, 30-second step, `valid_window=1`, 8 single-use recovery codes stored as HMAC-SHA-256 with legacy SHA-256 compatibility. TOTP secret is encrypted with Fernet; the key is derived from `FT_SECRET_KEY` with HKDF-SHA256. | M01.6, SEC-AUTH | MFA was not in DEC-007 |
| TD-M01-06 | Password reset delivery | `POST /auth/password/forgot` always returns the same message and issues a single-use, expiring, hashed token. Email/SMS delivery is out of approved scope (BE-001 section 4). For local demo/test only, `FT_EXPOSE_RESET_TOKEN=true` returns the token in the response. Default is `false`; in production the token must be delivered by an approved local channel. A pending reset token is invalidated when the user changes the password. Delivery requirements: `M01_Password_Reset_Delivery_Requirements.md`. | M01.5, SEC-349, BE-001 | Delivery channel not in scope |
| TD-M01-07 | Account data | Username, optional email, optional full name, password hash, role, status. Email is optional and unique when set (case-insensitive). Minimal account data rule in SEC-346 is noted; email is included because the module brief requires unique email handling. | SEC-346, user brief | SEC-346 note |
| TD-M01-08 | Privileged re-authentication | User role change, account status change, account deletion, role update and role-permission update require the acting administrator's current password in the request body. A user cannot change their own role or disable/delete their own account. | SEC-304, SEC-305, ST-AUTH-04/05 | SEC-305 |
| TD-M01-09 | Custom roles | `POST /roles` exists but returns 403 `forbidden` while `FT_ALLOW_CUSTOM_ROLES=false`. The approved three roles are the only roles by default. | M01.3 restriction | DEC-007 |
| TD-M01-10 | Account deletion | Soft delete: status `deleted`, username replaced with `deleted_user_{id}`, email/full name removed, password hash replaced with a random unverifiable hash, sessions and MFA removed, password-reset tokens invalidated. Audit rows remain (append-only). | M01.1, SEC-349 | Data-retention values not set |

## 3. Consequence for the register

FT-PM-03 still lists DEC-007 and DEC-012 as `Pending decision`. M01 code follows
these technical decisions. If the owner selects a different option, the
changed files are limited to `app/core/security.py`, `app/services/auth_service.py`
and related tests. No other approved architecture document (including ADR-001)
was changed.

## 4. Review of DEC-012 – password hashing

### 4.1 Technical issue

The approved requirements require passwords to be stored only as a salted
password hash (FR-M01-01, SEC-301) and name bcrypt or Argon2id as acceptable
options. The Decision Register has not selected one option. A weak or custom
scheme would expose stored credentials to offline cracking after a database
copy leak.

### 4.2 Selected implementation (TD-M01-01)

Argon2id through the maintained `argon2-cffi` package (version 23.1.0). Each
password gets a unique 16-byte salt. Parameters are time_cost=3, memory_cost=
65536 KiB (64 MiB), parallelism=4 and hash_len=32. The encoded hash starts with
`$argon2id$` and is verified with the library's constant-time verify function.
A dummy hash check is used for unknown or inactive users to reduce timing
leakage. Passwords are never logged, returned or stored in audit metadata.

### 4.3 Security implications

- Argon2id is memory-hard and resists GPU and ASIC cracking better than a
  simple salted SHA hash. It is the current OWASP-recommended default.
- Unique salts stop rainbow tables and identical-password comparison.
- The 64 MiB cost gives reasonable resistance while staying usable on a local
  SQLite-backed single-process backend. A login limiter and lockout reduce
  online attack value.
- The chosen parameters are a cost trade-off. If deployment hardware changes,
  the owner can raise `memory_cost`/`time_cost`; existing hashes remain valid
  because parameters are stored in each encoded hash.

### 4.4 Consistency with the approved architecture

Consistent. ADR-001 fixes Python/FastAPI and SQLite only; it does not select a
password hash. BE-001 and the security addendum recommend Argon2id. No new
service, database or library family is introduced beyond the approved Python
stack. Evidence: `test_core_security.py::test_password_hash_is_argon2id_and_salted`
and the security suite (64 tests passed on 2026-12-23).

### 4.5 Recommendation and status

**Recommendation:** approve TD-M01-01 and record DEC-012 as resolved with
"Argon2id through argon2-cffi". **Status:** formally pending owner decision
(DEC-012 remains `Pending decision` in FT-PM-03). This is not an unresolved
security defect; the implemented option is secure and tested.

## 5. Review of DEC-007 – token and role model

### 5.1 Technical issue

The Decision Register has not selected the authentication token model or
confirmed the role model. The backend needs a way to issue short-lived
credentials, end sessions on logout/password change, prevent refresh-token
replay, and enforce role permissions with default deny.

### 5.2 Selected implementation (TD-M01-02, TD-M01-03, TD-M01-09)

- **Access token:** signed JWT (HS256) with a 30-minute default lifetime. Claims
  include subject, username, role, session id (`sid`), unique token id (`jti`),
  type, issuer, audience, issued-at and expiry. The signing secret comes from
  `FT_SECRET_KEY`; startup requires at least 32 characters. Decoding allows
  only HS256 and checks issuer, audience, expiry and token type.
- **Refresh token:** opaque random token (not a JWT), stored only as a SHA-256
  hash in `auth_sessions`. Refresh rotates the token and atomically checks the
  old hash and revocation state. Reuse of an old token fails with 401. Logout,
  password change and password reset revoke sessions.
- **Roles:** exactly three approved roles (administrator, operator, viewer)
  seeded by migration. Permissions are checked on every protected route from
  the database role, with default deny. Custom role creation is disabled by
  default (`FT_ALLOW_CUSTOM_ROLES=false`).

### 5.3 Security implications

- A short access-token lifetime limits the window if a token leaks. Logout and
  revocation are enforced by checking the session row on each request, so a
  still-unexpired access token cannot be used after logout or account disable.
- Refresh tokens are high-entropy random values. Hashing at rest means a
  read-only database copy or backup does not expose usable refresh tokens.
- Rotation with an atomic compare-and-update stops two concurrent refresh
  requests from both succeeding. Verification test:
  `test_concurrency.py::test_concurrent_refresh_same_token_only_one_succeeds`.
- HS256 is symmetric. It is suitable for a single backend process that both
  issues and verifies tokens. The secret must stay only in the ignored `.env`;
  rotate it to end all sessions if it leaks.
- The role list matches FR-M01-02 exactly. The permission guard denied write
  routes to viewers and blocks privilege escalation in tests.
- The in-memory IP rate limiter is per process. The persisted account lockout
  and atomic failed-attempt counter still apply after restart or across
  concurrent failures. This is acceptable for the approved single-process
  local deployment; a multi-process deployment would need a shared limiter.

### 5.4 Consistency with the approved architecture

Consistent. ADR-001 approves FastAPI and a single backend process with SQLite;
the chosen opaque refresh session row uses the existing SQLite database and
adds no Redis or other store. Three roles match FR-M01-02 and the SEC-AUTH
addendum. No approved document is changed. The dependency versions were
updated during verification (PyJWT 2.15.1, cryptography 51.0.1, FastAPI
0.168.4, Starlette 1.11.2) to remove published vulnerabilities; the token
protocol and algorithms are unchanged. Evidence: auth API/security tests,
concurrency tests, pip-audit clean and Bandit clean on 2026-12-23.

### 5.5 Recommendation and status

**Recommendation:** approve TD-M01-02, TD-M01-03 and TD-M01-09 and record
DEC-007 as resolved with "JWT access token + opaque rotating refresh session;
three roles (administrator, operator, viewer); custom roles disabled by
default". **Status:** formally pending owner decision (DEC-007 remains
`Pending decision` in FT-PM-03). No security defect is open on this item.

## 6. Verification changes after the initial implementation

These changes strengthen the selected decisions. They do not change the
architecture or algorithms approved in sections 2–5.

| Change | Reason | Tests |
|---|---|---|
| Refresh rotation uses one conditional `UPDATE ... WHERE id=? AND refresh_token_hash=? AND revoked_at IS NULL` | Two concurrent refreshes with the same token could both pass a read-then-write check | `test_concurrent_refresh_same_token_only_one_succeeds` |
| Failed-login counter increment is one SQL `UPDATE` with window logic and lock check | Concurrent failed logins lost increments and bypassed lockout | `test_concurrent_failed_logins_lock_account_consistently` |
| Password change invalidates unused reset tokens | A reset token issued before a password change could still be used | `test_password_change_invalidates_pending_reset_token` |
| WAL fallback logs a warning instead of a silent `except/pass` | Bandit B110 and operational visibility | Bandit scan clean; `test_sqlite_pragmas` |
| Removed a runtime `assert` in login | Bandit B101; explicit 401 path is safer under `python -O` | Full regression suite |
| Pins updated: FastAPI 0.168.4, Starlette 1.11.2, PyJWT 2.15.1, cryptography 51.0.1, pytest 9.0.3 | pip-audit reported published vulnerabilities in old pins | Full regression suite (64 passed); pip-audit rerun |

## 7. Open process items

| Ref | Item | Owner action |
|---|---|---|
| DEC-007 | Token/role model | Approve TD-M01-02/03/09 in FT-PM-03 |
| DEC-012 | Password hash | Approve TD-M01-01 in FT-PM-03 |
| M01-R1 | Email/SMS reset-token delivery | Approve a local delivery channel; keep `FT_EXPOSE_RESET_TOKEN=false` in production |
| BLK-01 | SEC-001..300 baseline checklist text missing | Provide the original checklist before baseline mapping |
