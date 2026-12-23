# M01 – Error Codes

| Field | Value |
|---|---|
| Document ID | M01-ERR |
| Title | M01 Error Codes and Responses |
| Version | 1.0.0 |
| Status | Implemented |
| Date | 2026-12-23 |

## Response format

```json
{"error": "<code>"}
```

Validation errors add a safe field list with no submitted values:

```json
{"error": "validation_error", "errors": [{"field": "password", "message": "Password must be at least 12 characters"}]}
```

Server faults return `{"error": "internal_error", "request_id": "<uuid>"}`.
The request ID also appears in the `X-Request-ID` header and server log.
No stack trace, file path, SQL or secret appears in a response.

## Codes

| HTTP | `error` | Meaning | Seen on |
|---|---|---|---|
| 400 | bad_request | Malformed request or host/header rejection | middleware, trusted host |
| 401 | unauthorized | Missing, invalid, expired, tampered or revoked access token | protected routes |
| 401 | invalid_credentials | Wrong username/password, inactive account, bad MFA code | `/auth/login` |
| 401 | mfa_required | Password is correct and MFA code is required | `/auth/login` |
| 401 | invalid_mfa_code | Wrong TOTP/recovery code | `/auth/mfa/verify`, `/auth/mfa/disable` |
| 401 | invalid_reset_token | Reset token missing, expired or already used | `/auth/password/reset` |
| 403 | forbidden | Missing permission, role inactive, self role/status/delete attempt, custom roles disabled | many routes |
| 403 | reauthentication_required | Privileged action without current password | user/role changes |
| 403 | reauthentication_failed | Wrong current password for a privileged action | user/role changes |
| 403 | mfa_enrollment_required | Role requires MFA but user has not enabled it | `/auth/login` |
| 404 | not_found | Object not found or soft-deleted | `/users/{id}`, missing sessions |
| 405 | method_not_allowed | Wrong HTTP method | FastAPI |
| 409 | conflict | Duplicate username/email, existing role, MFA already enabled | user/role/MFA |
| 409 | mfa_already_enabled | MFA already enabled | `/auth/mfa/enroll`, `/auth/mfa/verify` |
| 413 | payload_too_large | Body over configured size limit (login 16 KiB, other 1 MiB default) | middleware |
| 422 | validation_error | Schema/policy validation failed | all inputs |
| 429 | too_many_attempts | Account locked after repeated failures | `/auth/login` |
| 429 | rate_limited | Per-IP login rate limit exceeded | `/auth/login` |
| 400 | mfa_not_enrolled | MFA verify/disable without enrollment | `/auth/mfa/*` |
| 500 | internal_error | Unexpected server fault | global handler |

## Headers

- `WWW-Authenticate: Bearer` on token 401.
- `Retry-After` on lockout/rate-limit responses when a wait time is known.
- `X-Request-ID`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`,
  `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on responses.
