# M01 – Password Reset Delivery Requirements

| Field | Value |
|---|---|
| Document ID | M01-RESET-DELIVERY |
| Title | Password Reset Token Delivery Integration Requirements |
| Version | 1.0.0 |
| Date | 2026-12-23 |
| Applies to | M01 Authentication and User Management (TD-M01-06) |
| Status | Requirements only – no email/SMS provider selected or enabled |

## 1. Current implementation

`POST /api/v1/auth/password/forgot`:

- Accepts a username (and optional email is not accepted; the response is the
  same for known and unknown users).
- Generates a random token with `secrets.token_urlsafe(32)` (at least 256
  bits of entropy).
- Stores only the HMAC-SHA-256 digest of the token in `password_reset_tokens` with an
  expiry (default 15 minutes) and a single-use `used_at` marker.
- Returns the same generic message for known and unknown users.
- Returns the plaintext token only when `FT_EXPOSE_RESET_TOKEN=true`. The
  default is `false`, so production responses contain `"reset_token": null`.
- Does not write the token to logs or audit metadata. Audit records only
  `password_reset_requested` with identifiers.
- Marks the token used inside the reset transaction. A reused, expired or
  invalid token returns 401 `invalid_reset_token`.
- Invalidates pending reset tokens when the user changes the password.

## 2. What is still missing

There is no delivery channel. The approved M01 scope did not select an email
or SMS provider, and no provider is installed, configured or enabled. Do not
enable `FT_EXPOSE_RESET_TOKEN=true` in production and do not return a token in
the API response as a substitute for delivery.

## 3. Delivery integration requirements (for the owner-approved channel)

Any email or SMS integration added in a later task must meet all of these:

1. **Channel approval:** the owner approves the provider and the sender
   identity first. Do not invent or silently add a provider.
2. **Token source:** call the existing reset service; never generate a second
   token format. The token is generated only once, after the generic response
   decision.
3. **No enumeration:** the HTTP response time and body must stay the same for
   known and unknown usernames. Send delivery asynchronously or after the
   response, and do not reveal delivery success or failure to the caller.
4. **No token in response or logs:** the token goes only to the delivery
   adapter. It must never be logged, put in audit metadata, URL query strings
   of the API, error messages, analytics or frontend storage.
5. **Link construction:** build the reset link from a configured trusted
   frontend base URL. URL-encode the token. Do not trust the Host header.
   Use HTTPS outside localhost.
6. **Secret handling:** provider API keys live only in ignored environment
   variables (for example, `FT_SMTP_PASSWORD` or `FT_SMS_API_KEY`) and never
   in code, tests, docs, frontend `NEXT_PUBLIC_*` variables or chat. Load them
   through the existing `FT_*` settings pattern.
7. **Account data:** send to the user's stored email or phone only. If the
   account has no usable destination, do not reveal that fact in the forgot
   response. Email must be validated again at send time to avoid header
   injection.
8. **Rate limits:** add a separate per-account and per-IP delivery rate limit
   so the endpoint cannot be used for mail/SMS flooding or cost abuse. Keep the
   existing generic response and the login limiter unchanged.
9. **Expiry and single use:** keep the existing 15-minute expiry, hashed
   storage and single-use rule. Delivery failure must not create a usable
   bypass.
10. **Failure handling:** log only an event type and internal user id. Provider
    error text must not be returned to the client or logged with the token.
    A failed send must not make the forgot response different.
11. **Testing:** add tests for generic response, no token in logs/response,
    hashed storage, expired/reused token rejection and rate limits. Use a fake
    transport in tests; never call a real provider from the test suite.
12. **Configuration default:** keep `FT_EXPOSE_RESET_TOKEN=false` by default
    and in production. If a local demo needs it, set it only in an ignored
    local `.env` and document that the value must not be copied to production.

## 4. Verification evidence for the existing workflow

Test file: `backend/tests/security/test_password_reset_security.py` (5 tests):

- token stored as HMAC-SHA-256 digest with legacy SHA-256 compatibility, not plaintext, with expiry and `used_at=null`;
- reset succeeds once; second use returns 401 `invalid_reset_token`;
- expired token returns 401; invalid tokens are rejected;
- response hides `reset_token` when `FT_EXPOSE_RESET_TOKEN=false` and the
  default setting is `False`;
- token and new password do not appear in captured logs;
- password change invalidates a pending reset token.

Additional existing tests: `test_auth_api.py::test_password_reset_flow_single_use`
and `test_password_reset_rejects_bad_token_and_password_reuse`.

No delivery provider is required for these tests. No production token exposure
is enabled.
