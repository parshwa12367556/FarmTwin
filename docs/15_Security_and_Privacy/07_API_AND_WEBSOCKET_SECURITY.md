# FarmTwin – API and WebSocket Security Design

| Field | Value |
|---|---|
| Document ID | SEC-API |
| Title | API and WebSocket Security Design |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial design (Stage A, item 9) |

## 1. Purpose and status

This is the Stage A design for REST API and WebSocket security. The endpoint list is in FT-DOC-24 (Batch 4). **Design only. No code exists.** All controls are `NOT STARTED`.

## 2. API security rules

| ID | Rule | SEC |
|---|---|---|
| API-01 | Authenticate every route except login and health. Missing or bad token gives 401. | 303 |
| API-02 | Check role and object permission on the backend for every route. Default deny. | 303, 327 |
| API-03 | Validate all input with backend schemas (Pydantic): type, length, range, enum. Bad input gives 422/400 and no state change. | 326 |
| API-04 | Use SQLAlchemy bound parameters only. No raw SQL built from strings. | 325 |
| API-05 | Return generic error bodies. No stack trace, file path, SQL, secret or internal ID. Detail goes to the server log only. | 334 |
| API-06 | Restrict CORS to the known dashboard origin. No wildcard with credentials. | 332 |
| API-07 | Set request size limits on every route; set tighter limits on login and upload. | 331 |
| API-08 | Apply rate limits to login, upload, command and AI routes. Return 429 when the limit is exceeded. | 331 |
| API-09 | No route may write sensor values or device state from user input. Telemetry comes only from MQTT. | 342 |
| API-10 | Input files pass the upload pipeline in the AI security design. | 335 |
| API-11 | Command routes pass role check, interlock check and replay protection before publish. | 345 |
| API-12 | Security event log: login, lockout, role change, device enable or disable, interlock refusal, settings change. | 351 |

## 3. Sensitive routes and checks

| Route group | Risk | Extra checks |
|---|---|---|
| `/auth/*` | Brute force, token abuse | Rate limit, lockout, generic errors, no token in log |
| `/users/*` | Privilege escalation | Administrator only; no self-role change; re-entry for changes |
| `/devices/*` | Credential and control abuse | Administrator for write; object check; secret shown once only |
| `/commands/*` | Unsafe rover or pump action | Operator+; interlock check; one active movement command; replay protection |
| `/ai/upload` and AI prediction routes | Malicious file, data leak | Operator+; upload pipeline; result belongs to uploader; image access check |
| `/history/*`, `/reports/*` | Data leak (GPS, farm data) | Object check; role check; source labels in export |
| `/settings/*` | Unsafe thresholds | Administrator; range validation; change log |
| `/ws` | Spoofed state, flood | Token before subscribe; origin check; message size and count limit |

Proposed numeric limits (size, rate, lockout window) are **not set in this document**. They are set in configuration, tested, and recorded with measured results in PH-04/PH-05.

## 4. Error response contract

| Case | Status | Body |
|---|---|---|
| Missing or invalid token | 401 | `{"error": "unauthorized"}` |
| Wrong role or object permission | 403 | `{"error": "forbidden"}` |
| Unknown object for this user | 404 | `{"error": "not_found"}` |
| Validation failure | 422 | field error list, no internal detail |
| Rate or size limit | 429 / 413 | short message with retry hint where allowed |
| Safety interlock refusal | 409 | `{"error": "stopped_safety", "reason": "..."}` |
| Server fault | 500 | `{"error": "internal_error"}` plus a log correlation ID |

The correlation ID links to the server log. The body never contains the exception text.

## 5. WebSocket security

| Item | Rule | SEC |
|---|---|---|
| Handshake | Token required in the connect message or header before any subscription; invalid token closes the socket | 333 |
| Origin check | Allow only the configured dashboard origin | 333 |
| Subscribe | Client sends `subscribe` with a device ID; server checks device permission before adding the client | 327, 333 |
| Events sent | Server sends only events for allowed devices: telemetry, device status, command state, alert and safety events | 333 |
| Client to server | Only `subscribe`, `unsubscribe`, `ping`. No client message can change device state or sensor values. | 342 |
| Message size and count | Small maximum message size and a message-rate cap; exceed closes the socket and logs the event | 333 |
| Server broadcast | Origin is always server state (C-STATE or services). No relay of client text. | 342 |
| Output escaping | The Next.js/React client renders all text as data, escaped; no `dangerouslySetInnerHTML` for server text | 336 |

## 6. Security headers and browser hardening

Proposed for PH-02 (values to be set and tested; not claimed now): `Content-Security-Policy` with self origin only, `X-Content-Type-Options: nosniff`, `Referrer-Policy`, frame restriction, no third-party scripts (SEC-350).

## 7. Threat coverage

| Threat | Answer |
|---|---|
| THR-02 role bypass | API-01, API-02, WS subscribe check |
| THR-04 unauthorized command | API-11, role and interlock checks |
| THR-09 / flood | API-07, API-08, WS message limits |
| THR-11 malicious upload | Upload pipeline reference (SEC-AI file) |
| THR-12 script injection | Output escaping, CSP |
| THR-16 Twin state change | API-09, WS no state write |
| THR-18 SQL injection / IDOR | API-03, API-04, object permission check |
| THR-23 data leak | History and report object checks |

## 8. Verification

Tests: ST-API-01..08, ST-RATE-01..02, ST-SECRET-03. Status: NOT STARTED. Evidence format is in `15_SECURITY_TEST_PLAN.md`.

## 9. Open items

| Ref | Item |
|---|---|
| DEC-008 | Frontend delivery affects origin list and cookie or token transport |
| DEC-013 | Dynamic scan tool and timing |
| FT-DOC-24 | Endpoint level detail (Batch 4) |
| Limits | Size, rate and lockout values set after tests |
