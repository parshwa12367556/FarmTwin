# CodeQL `py/weak-sensitive-data-hashing` Remediation

## Finding

The original finding was at `backend/app/core/security.py:158` in `hash_token()`.

## Root cause

The function used plain SHA-256 for opaque refresh, password-reset, and MFA recovery tokens. SHA-256 is not a weak password hash for high-entropy random tokens, but it provides no database-compromise protection because an attacker who obtains the database also obtains an offline-verifiable digest.

## Passwords

No password hashing change was required. Passwords continue to use Argon2id with unique salts and the existing verification parameters.

## Implemented token design

New refresh, reset, MFA recovery, and device credential digests use HMAC-SHA-256 with keys derived from `FT_SECRET_KEY` in separate domains.

Existing SHA-256 records remain compatible:

- Refresh-token lookup accepts the new HMAC and legacy SHA-256 digest, and successful rotation writes the new digest.
- Password-reset lookup accepts both digest forms and successful reset migrates the record to HMAC-SHA-256.
- MFA recovery-code verification accepts both digest forms and removes a code after first use.
- Device credentials accept both forms; newly registered and rotated credentials use HMAC-SHA-256.

No migration or column-width change is required: stored digests remain 64 hexadecimal characters.

## Comparison and lifecycle

Digest comparisons use `hmac.compare_digest`. Token generation uses `secrets`; refresh rotation remains atomic; reset tokens remain expiring and single-use; MFA recovery codes remain single-use; device credentials remain revoked/rotatable.

## Verification

- Focused authentication and token tests passed.
- Full backend test suite passed.
- Python compilation passed.
- `pip-audit`: no known vulnerabilities.
- Bandit: exit 0 with no findings.
- Gitleaks 8.30.1 worktree scan: no leaks found after removing the tracked Gitleaks executable and vendor README.

## CodeQL status

The narrow legacy SHA-256 compatibility helpers are explicitly documented at their call sites. The active digest path no longer uses plain SHA-256 for newly generated or stored token values. CodeQL should resolve the original finding after the next repository analysis. Physical GitHub alert closure requires the authenticated CodeQL scan to run on `main`.
