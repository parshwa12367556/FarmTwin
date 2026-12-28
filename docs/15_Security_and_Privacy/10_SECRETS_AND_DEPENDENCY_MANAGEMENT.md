# FarmTwin – Secrets and Dependency Management

| Field | Value |
|---|---|
| Document ID | SEC-SECRET |
| Title | Secrets and Dependency Management |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial plan (security addendum) |

## 1. Purpose and status

This document covers secret storage, rotation and dependency management for the approved stack, including the Next.js frontend (ADR-001). **Plan only. No scan, install or rotation has been done. No control is verified.**

## 2. Secret inventory

| Secret | Used by | Storage | In git | In frontend |
|---|---|---|---|---|
| `FT_SECRET_KEY` (token signing) | Backend | Ignored `.env` | Never | Never |
| `FT_MQTT_PASSWORD`, `FT_MQTT_USER` | Backend | Ignored `.env` | Never | Never |
| `FT_AI_TOKEN` | Backend, AI service | Ignored `.env` | Never | Never |
| Device secrets (rover, simulator) | Broker, device, backend | Broker password file; protected devices table; per-device device config | Never | Never |
| Broker password file | Mosquitto | Local file with restricted permissions | Never | Never |
| `FT_ACCESS_TOKEN_MINUTES` and timeouts | Backend | `.env` (not secret, but config) | Excluded | — |
| Colab secrets (dataset or storage tokens if used) | Training notebooks | Colab secret store, not notebook text | Never | — |
| `NEXT_PUBLIC_API_BASE`, `NEXT_PUBLIC_WS_URL` | Frontend | Build-time public env | Not secrets | Public by design |

Rule: anything prefixed `NEXT_PUBLIC_` is visible to every browser user. Never place a secret in a public frontend variable.

## 3. Secret handling rules

| ID | Rule | SEC |
|---|---|---|
| SM-01 | Secrets live only in an ignored env file or a local protected file. Never in docs, source, test fixtures or logs. | 314 |
| SM-02 | `.gitignore` must cover `.env`, env variants, database files, backups, broker password file, device config files and model folders. The current `.gitignore` is empty; this is an action for PH-02 before the first commit. | 314 |
| SM-03 | Error bodies and logs contain no password, token, secret value or full device credential. | 352 |
| SM-04 | A failed secret scan stops the phase exit until the secret is removed and, if committed, rotated and history cleaned. | 355 |
| SM-05 | The frontend gets only public config values from `NEXT_PUBLIC_*`; refresh tokens use HttpOnly storage where used. | 314 |
| SM-06 | One secret per device. No shared hardcoded production credential in firmware. | 317 |
| SM-07 | Secrets are not sent through chat, issues, screenshots or documents. | — |

## 4. Rotation and revocation

| Secret | Rotation when | Steps (proposed) |
|---|---|---|
| JWT secret | Suspected leak, before demo if exposed in session | Generate new value, restart backend, all sessions end |
| Device secret | Device lost, suspected leak, device replaced | Create new secret, update broker password file and device config, restart broker, old entry removed |
| Broker password | Suspected leak, test period end | Update broker file and env, restart broker and backend |
| AI token | If AI service is exposed beyond localhost | Rotate in both env files |
| Disabled device | Immediately | Remove broker account or block identity; backend rejects messages |

Revocation is not done until the old secret is removed and a connection with the old secret fails (covered by ST-MQTT-01 and ST-MQTT-07).

## 5. Dependency management

| Item | Rule | SEC |
|---|---|---|
| Python dependencies | Pinned versions in `requirements.txt` (backend, AI service). Clean install test before phase exit. | 356 |
| Node dependencies | Next.js app has `package.json` and a lockfile; lockfile committed; clean install test. | 356 |
| Audit timing | `pip-audit` and `npm audit` at each phase exit and before release; Gitleaks and Bandit alongside. | 355, 356 |
| Triage | Every finding gets severity, reachability check, owner and action: upgrade, patch, accept with reason, or reject as not reachable. | 359 |
| Records | Reports saved under the evidence folder and listed in `20_DEPENDENCY_AUDIT_REPORT.md`. | 356 |
| Updates | Security updates applied and regression tested; no blind mass upgrades before demo. | 357 |
| Adding a package | Check need, licence, maintenance and size before adding. No package for a task the standard library or approved libraries do. | — |
| Tools are evidence only | A clean scan does not prove there are no vulnerabilities. Manual review and tests remain required. | — |

## 6. Proposed scan commands (not run yet)

These are planned commands, to be verified in PH-04 when repositories and tools exist. They are not evidence.

| Tool | Planned scope | Planned command form |
|---|---|---|
| Gitleaks | Repo files and history | `gitleaks detect --source . --report-format json --report-path <evidence path>` |
| Bandit | Backend and AI service Python code | `bandit -r backend ai_service -f json -o <evidence path>` |
| pip-audit | Backend and AI service requirements | `pip-audit -r requirements.txt` (one file per service) |
| npm audit | Next.js frontend | `npm audit --json` in `frontend/` |

Do not install every available tool. Selected set and reasons: `05_SECURITY_ARCHITECTURE.md`, Section 6 (DEC-013 pending).

## 7. Threat coverage

| Threat | Answer |
|---|---|
| THR-19 secret in repo or frontend | SM-01..SM-07, ST-SECRET-01, ST-SECRET-02 |
| THR-24 vulnerable dependency | Pinning, pip-audit, npm audit, triage, retest |
| THR-03 token leak | SM-03, no token logging |

## 8. Verification

Tests: ST-SECRET-01..03, ST-SAST-01, ST-DEP-01. Status: NOT STARTED. Evidence format: `15_SECURITY_TEST_PLAN.md`.

## 8.1 Password and high-entropy token digests

Passwords are hashed with Argon2id and retain per-password salts. They must
not use HMAC-SHA-256 or plain SHA-256.

High-entropy refresh, password-reset, MFA recovery and device credentials are
stored only as digests. New values use HMAC-SHA-256 with a key derived from
`FT_SECRET_KEY` in separate security domains. The server secret remains outside
the database and must never be committed. A rotated server secret invalidates
existing keyed digests and sessions as an intentional key-rotation effect.

Existing SHA-256 records remain readable through a narrow compatibility path.
Successful refresh and password-reset operations migrate the relevant record to
HMAC-SHA-256. MFA recovery codes remain single-use; legacy entries are accepted
once and removed after use. No database migration is required because the
stored column width remains 64 hexadecimal characters.

All random token values use `secrets`-based generation. Stored digest
comparisons use `hmac.compare_digest`; refresh, reset and MFA lifecycles retain
expiry, revocation or single-use checks.

## 9. Open items

| Ref | Item |
|---|---|
| DEC-013 | Tool set and timing |
| `.gitignore` | Still empty; add secret and data patterns in PH-02 |
| FT-DOC-66 | Installation and dependency list (Batch 8) |
