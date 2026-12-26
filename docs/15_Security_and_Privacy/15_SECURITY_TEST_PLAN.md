# FarmTwin – Security Test Plan

| Field | Value |
|---|---|
| Document ID | SEC-TEST |
| Title | Security Test Plan |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (security addendum, Batch 1 integration) |
| 0.2.0 | 2026-12-21 | Developer | Added ST-DB-05..07 for ADR-001 SQLite rules (foreign keys, transactions, WAL, retention) |

## 1. Purpose and status

This document is the security testing strategy and the list of security tests. Test IDs `ST-<AREA>-nn` are used by the security control register (`03_SECURITY_CONTROL_REGISTER.csv`). **No test has run yet.** No evidence exists. Every control is `NOT STARTED`.

These tests complement the functional test groups `TC-...` from FT-DOC-07; Batch 7 maps them.

## 2. Test levels

| Level | When | Scope | Gate |
|---|---|---|---|
| L-1 Unit and component | During development | Validation, hashing, ACL parsing, replay checks | Stage B |
| L-2 Integration | End of each module | Backend + broker + simulator end to end | Stage C |
| L-3 System and security | Before release | Roles, APIs, MQTT, firmware, AI, Twin, backup | Stage D |
| L-4 Regression | After each fix, each gate | Re-run affected tests | Stages C, D, E |

Database tests ST-DB-01..07 follow the binding SQLite rules DBR-01..DBR-10 in `03_System_Architecture/ADR-001-Technology-Stack.md`.

Rules:

1. A test runs only in a named environment: localhost, simulator, or hardware.
2. Dynamic tests (ZAP, flood tests) run only on the local app with owner permission.
3. Each test has a defined expected result (in the tables below).
4. Each run records: test ID, date, environment, tool version, result (PASS/FAIL), evidence path.
5. A FAIL stays in the vulnerability register until fixed and retested.
6. Never write an expected result into the evidence as if it happened.

## 3. Evidence record format

| Field | Rule |
|---|---|
| Test ID | `ST-...` from this plan |
| Date and time | UTC ISO-8601 |
| Environment | e.g. `localhost Windows 8 GB, simulator, backend 0.x` |
| Build / commit | Repository commit or file hash |
| Result | PASS or FAIL |
| Evidence | Report file path, screenshot file path, or log excerpt path |
| Tester | Developer name |
| Notes | Deviation, related finding ID |

Evidence lives in the evidence folder (to be created in PH-04) and is referenced from the register `Evidence_Reference` column.

## 4. Test cases – authentication (ST-AUTH)

| ID | Purpose | Setup | Expected result | SEC |
|---|---|---|---|---|
| ST-AUTH-01 | Password hash | Create user with known password; inspect DB row | Stored value is a hash (not the password); verify function returns true; hash format matches choice in DEC-012 | 301 |
| ST-AUTH-02 | Token lifetime and logout | Log in; wait past expiry; call protected route; logout then reuse token | Expired token gets 401; after logout refresh and reuse fail | 302 |
| ST-AUTH-03 | Role gate on every route | Call every protected route with viewer, operator, admin, no token | Viewer blocked on write routes (403); operator blocked on admin routes (403); no token 401; admin allowed | 303 |
| ST-AUTH-04 | Privilege escalation | Operator calls user-role change and device disable routes; user tries to change own role | All refused with 403; no record change | 304 |
| ST-AUTH-05 | Elevated action | Admin changes a device secret or user role | Password re-entry (or elevation window) required; refusal without it | 305 |
| ST-AUTH-06 | Failed login limit | Submit wrong password repeatedly | Delay or lock after configured count; event in security log; no password in log | 306 |
| ST-AUTH-07 | No default password | Fresh install | No default account with a known password; admin setup needs a strong password | 307 |

## 5. Test cases – API and WebSocket (ST-API, ST-RATE)

| ID | Purpose | Setup | Expected result | SEC |
|---|---|---|---|---|
| ST-API-01 | Input validation | Send wrong types, missing fields, overlong strings, bad enums to routes | 4xx with field errors; no state change; server stays up | 326 |
| ST-API-02 | IDOR and ownership | User A calls routes for a device or record owned by user B | Refused (403 or 404); no data returned | 327 |
| ST-API-03 | Error leakage | Force server errors with bad input | Response has generic message; no stack trace, path, SQL or secret; detail only in server log | 334 |
| ST-API-04 | WebSocket auth and origin | Connect to `/ws` without token, with bad origin, with valid token, subscribe to a foreign device | Bad token or origin refused; foreign device subscribe refused; event stream limited to allowed device | 333 |
| ST-API-05 | CORS | Send cross-origin request with unknown origin and with dashboard origin | Unknown origin not allowed; dashboard origin allowed without wildcard | 332 |
| ST-API-06 | No state write from UI | Try to POST a sensor value or device state from dashboard route | No such write path exists; route returns 404 or 405 | 342 |
| ST-API-07 | Command authorization and interlock | Viewer sends movement command; operator sends command while E-stop active or device offline | Viewer refused; unsafe command refused with `stopped_safety`, no MQTT publish | 345 |
| ST-API-08 | Security event log | Trigger login failure, role change, device disable, interlock refusal, settings change | Each appears in the log with UTC time, user, event type | 351 |
| ST-API-09 | M07 mutation permission | Viewer and operator call boundary, zone and sensor-position create/update/delete routes | All mutation requests return 403; no record is changed | 303, 327 |
| ST-RATE-01 | API limits | Send rapid login, upload and command requests over the configured limit | Extra requests refused (429) after limit; service stays up | 331 |
| ST-RATE-02 | Command burst alert | Simulate a burst above the configured rate | Detection logged and alert raised (proposed) | 353 |

## 6. Test cases – MQTT and replay (ST-MQTT, ST-REPLAY)

| ID | Purpose | Setup | Expected result | SEC |
|---|---|---|---|---|
| ST-MQTT-01 | Device authentication | Connect with no credentials, wrong password, valid device credentials | No credentials and wrong password refused; valid device accepted | 308 |
| ST-MQTT-02 | Topic ACL | Device A subscribes to device B telemetry and command topics and publishes to B topics | Publish denied and message not delivered; own subtree allowed | 309 |
| ST-MQTT-03 | Topic separation | Inspect broker subscriptions and retained flags | Command topic not retained; telemetry, status, ACK, event, command separate | 310 |
| ST-MQTT-04 | Message validation and limits | Send malformed JSON, missing fields, wrong schema version, out-of-range value, oversized message, rapid messages | Each rejected and logged; valid message accepted; no crash | 311 |
| ST-MQTT-05 | TLS check | Connect over TLS when configured for network deployment | TLS handshake works with certificate; plain port closed or restricted in network mode | 313 |
| ST-MQTT-06 | Link loss | Stop simulator or drop Wi-Fi; wait deadman timeout | Actuators stop command sent to closed device; pending commands failed; new actuator commands blocked while offline | 315 |
| ST-MQTT-07 | Device disable | Admin disables device; device publishes telemetry | Message not accepted; broker or backend blocks the device | 316 |
| ST-MQTT-08 | Source label | Simulator publishes telemetry; inspect stored record; try to publish `measured` from simulator | Stored source is `simulated`; firmware-style `measured` from simulator identity is rejected or flagged per SEC-343 | 343 |
| ST-MQTT-09 | Simulator cannot control rover | Simulator tries to publish on rover command topic or subscribe to it | Broker ACL denies; rover does not react | 344 |
| ST-REPLAY-01 | Command replay | Capture a command; publish it again after ACK; publish with expired `expires_at` | Second execution refused; expired command rejected with ACK `rejected`; no second motion or pump cycle | 312 |
| ST-REPLAY-02 | Duplicate messages | Publish the same telemetry `msg_id` twice; send a second ACK for one command | Telemetry stored once; second ACK ignored | 329 |

## 7. Test cases – database (ST-DB)

| ID | Purpose | Setup | Expected result | SEC |
|---|---|---|---|---|
| ST-DB-01 | Query safety | Code review and input fuzz of filters and IDs | All queries use bound parameters; no raw SQL with user input | 325 |
| ST-DB-02 | Constraints | Insert duplicate device ID, duplicate `command_id`, orphan foreign key | Database or layer rejects; no duplicate row | 328 |
| ST-DB-03 | File protection | Check web routes and folders for DB file and backups | DB file not reachable by HTTP; permissions limited | 330 |
| ST-DB-04 | Log integrity and time | Trigger safety events; inspect storage | Events stored with UTC time; not editable from dashboard | 354 |
| ST-DB-05 | Foreign keys and transactions | Check connection pragma; try an orphan insert; force a failure inside a multi-step command or irrigation state change | `PRAGMA foreign_keys` is ON; orphan insert refused; failed transaction rolls back fully with no partial state | 361 |
| ST-DB-06 | Concurrency | Run telemetry ingest while API requests read and write; inspect journal mode and busy timeout | WAL mode active where enabled; no lock error exposed to users; no lost or duplicated records | 362 |
| ST-DB-07 | Retention and archival | Configure a retention rule; attempt deletion without export; run archive/export then cleanup | Rule applies as configured; deletion needs export or confirmation; archived count matches removed count | 363 |

## 8. Test cases – firmware and physical safety (ST-FW, ST-ESTOP)

| ID | Purpose | Setup | Expected result | SEC |
|---|---|---|---|---|
| ST-FW-01 | Command validation | Send unknown command type, bad parameters, expired command, message from wrong device | Rejected with ACK `rejected`; no motor or pump action; event logged | 318 |
| ST-FW-02 | Safe limits | Command speed above cap, pump run above maximum, obstacle present | Speed capped; pump stops at maximum run time; obstacle stops movement | 319 |
| ST-FW-03 | Link loss and deadman | Disconnect broker during motion and during pump run | Device stops within its deadman timeout; no running actuator left | 321 |
| ST-FW-04 | Secure boot assessment | Check ESP32 module and Arduino platform support for secure boot, flash encryption and signing | Written finding: supported or not; if not, risk recorded with compensating controls | 323 |
| ST-FW-05 | Enclosure and flashing | Inspect access and flashing procedure | Electronics not open to casual access; actuators isolated during USB flashing | 324 |
| ST-ESTOP-01 | Emergency stop cuts power | Press latching E-stop while motors and pump run (simulator check first, then hardware) | Motor and pump rails dead; state reported; backend blocks actuator commands | 320 |
| ST-ESTOP-02 | No auto-resume | Release and reset E-stop without a new command | Rover and pump stay stopped; a new explicit operator command is needed | 322 |

## 9. Test cases – AI and uploads (ST-AI, ST-UPLOAD)

| ID | Purpose | Setup | Expected result | SEC |
|---|---|---|---|---|
| ST-AI-01 | Model integrity | Black-box file check: swap model file or remove checksum entry | Unregistered or changed file not loaded; error shown; event logged | 337 |
| ST-AI-02 | Dataset leakage check | Inspect recorded splits and provenance table | No test image in train set; licence and source recorded per dataset | 338 |
| ST-AI-03 | Prediction validation and abstain | Send bad input, low-confidence image, unsupported crop image | Bad input gets 4xx; low-confidence returns abstain; model version stored | 339 |
| ST-AI-04 | No action from AI | Submit disease, pest and fertilizer requests | No MQTT command or actuator change occurs; advisory shows sources; chemical content shows warning | 340 |
| ST-UPLOAD-01 | Upload validation | Send text file renamed `.jpg`, over-large image, path traversal filename, empty file | Each rejected with 4xx; stored files outside public path with safe names | 335 |
| ST-UPLOAD-02 | Untrusted output | Image with script-like filename; label text with HTML characters | Displayed escaped; no script runs in dashboard | 336 |
| ST-UPLOAD-03 | Image access control | Request another user's image or prediction without permission | Refused; no public image URL works | 341 |

## 10. Test cases – privacy (ST-PRIV)

| ID | Purpose | Setup | Expected result | SEC |
|---|---|---|---|---|
| ST-PRIV-01 | Data minimisation | Inspect user table and account form | Only username, hash and role stored; no unneeded personal fields | 346 |
| ST-PRIV-02 | GPS access | Viewer/operator access to GPS history for a device they may not use | Refused; map and track not shown | 347 |
| ST-PRIV-03 | Image metadata | Upload image with GPS EXIF data | Location metadata removed or not exposed in stored copy | 348 |
| ST-PRIV-04 | Retention and delete | Apply retention setting; delete user data as admin | Export or confirmation needed; deletion works and is logged | 349 |
| ST-PRIV-05 | No external calls | Open dashboard with network monitor, offline | No request to third-party tracker, font, CDN or analytics | 350 |

## 11. Test cases – secrets, scans and process (ST-SECRET, ST-SAST, ST-DEP, ST-REG, ST-BACKUP)

| ID | Purpose | Setup | Expected result | SEC |
|---|---|---|---|---|
| ST-SECRET-01 | Secret scan | Run Gitleaks on repo and history | Report present; no secret found; any hit removed and history cleaned | 314, 355 |
| ST-SECRET-02 | Device secret handling | Inspect firmware config and repo | No shared hardcoded production secret; provisioning method recorded | 317 |
| ST-SECRET-03 | Log secret check | Review log output after login, command and device actions | No password, token or full credential in logs | 352 |
| ST-SAST-01 | Static analysis | Run Bandit on backend and AI service | Report present; findings triaged; high findings fixed or accepted with reason | 356 |
| ST-DEP-01 | Dependency audit | Run pip-audit on pinned requirements | Report present; no known high or critical vulnerability unresolved | 356 |
| ST-REG-01 | Security regression | Re-run affected ST tests after a fix | Failed test now passes; no new failures in related tests | 357 |
| ST-REG-02 | Vulnerability register | Review register entries | Each open finding has owner, fix plan and status; closed ones have retest evidence | 359 |
| ST-REG-03 | Release gate | Review acceptance criteria SAC-01..SAC-12 | All met with evidence; owner approval recorded before any deployment | 360 |
| ST-BACKUP-01 | Backup and restore | Copy DB before migration; restore the copy into a clean folder; start backend | Restored data matches; app runs; test recorded | 358 |

## 12. Verification schedule

Follows FT-PM-01 gates and `00_SECURITY_FRAMEWORK_BASELINE.md`, Section 9:

| Gate | Tests to run |
|---|---|
| G-02 (PH-04) | ST-AUTH-01..07, ST-API-01, ST-SECRET-01, ST-SAST-01, ST-DEP-01 |
| G-03 (PH-05, PH-06) | ST-API-02..04, ST-REPLAY-01..02, ST-RATE-01, ST-MQTT-04, ST-MQTT-06, ST-FW-01..03 (simulator) |
| G-04 (PH-07, PH-08) | ST-MQTT-01..03, ST-MQTT-05, ST-MQTT-07..09, ST-API-05, ST-API-07 |
| G-05 (PH-09, PH-10) | ST-API-06, ST-API-08, ST-DB-01..07, ST-PRIV-01, ST-PRIV-02, ST-PRIV-04, ST-PRIV-05 |
| G-06 (PH-11, PH-12) | ST-AI-01..02, ST-SECRET-02 |
| G-07 (PH-13) | ST-FW-04..05, ST-ESTOP-01..02, ST-AI-03..04, ST-UPLOAD-01..03, ST-PRIV-03 |
| G-08 (PH-14) | ST-SECRET-03, ST-RATE-02, ST-BACKUP-01, ST-REG-01..03, plus re-run of all tests on the final build |

## 13. Open items

| Ref | Item |
|---|---|
| BLK-01 | Baseline controls SEC-001..SEC-300 not mapped yet; their test IDs will be added here |
| DEC-013 | Tool confirmation and run timing |
| Evidence folder | Path to be created in PH-04; register column waits until then |
| Limits (ST-RATE-01) | Configured values set after measurement; not invented here |
