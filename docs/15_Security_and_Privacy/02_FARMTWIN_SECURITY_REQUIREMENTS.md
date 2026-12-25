# FarmTwin – FarmTwin-Specific Security Requirements

| Field | Value |
|---|---|
| Document ID | SEC-REQ |
| Title | FarmTwin-Specific Security Requirements |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial draft (security addendum, Batch 1 integration) |
| 0.2.0 | 2026-12-21 | Developer | Added SEC-361..363 for SQLite rules from ADR-001 |

## 1. Purpose

This document adds security controls that the general checklist does not cover fully: the rover hardware, MQTT link, ESP32 firmware, GPS, crop images, AI and Digital Twin. IDs SEC-301..SEC-363 come after the 300 baseline IDs. Original IDs SEC-001..SEC-300 are not changed. The 300 baseline items are now mapped in `03_SECURITY_CONTROL_REGISTER.csv`; BLK-01 is resolved for the checklist text (2026-12-25).

## 2. Rules

- Priority: `Must`, `Should`, `Could`.
- Every control starts as `NOT STARTED` in the register.
- Linked requirements use FT-DOC-07 IDs and help trace design to security.
- "Module" uses M01..M22. "ALL" means every module.
- No control is marked implemented or verified by writing this document.

## 3. Authentication and authorization (SEC-301..307)

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-301 | Store passwords only as Argon2id or a correctly configured bcrypt hash. No plain text, no reversible encryption. Choice recorded in DEC-012. | Must | M01 | NFR-SEC-01, FR-M01-01 | ST-AUTH-01 |
| SEC-302 | Access tokens have a short lifetime (proposed 30 minutes, to be set in config). Logout ends the session. Tokens are not stored in URLs or logs. | Must | M01 | NFR-SEC-02, FR-M01-03 | ST-AUTH-02 |
| SEC-303 | Every protected REST route and WebSocket action checks the role on the backend. Default is deny. Hiding a button is not authorization. | Must | ALL | NFR-SEC-03, FR-M01-02 | ST-AUTH-03 |
| SEC-304 | Block privilege escalation: only an administrator can change roles or enable/disable users or devices. A user cannot change their own role. | Must | M01, M02 | FR-M01-04, FR-M02-04 | ST-AUTH-04 |
| SEC-305 | Privileged actions (user, device, secret, threshold changes) need password re-entry or a short-lived elevation window where practical. | Should | M01, M02, M16 | FR-M01-04, FR-M16-01 | ST-AUTH-05 |
| SEC-306 | Limit failed logins with delay or lock and log each failure. Locked and failed events appear in the security log. | Should | M01 | FR-M01-05 | ST-AUTH-06 |
| SEC-307 | No default password ships with the system. Administrator creation needs a strong password. | Must | M01 | FR-M01-04 | ST-AUTH-07 |

## 4. IoT and MQTT (SEC-308..316)

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-308 | Each device has its own unique broker username and secret. Anonymous access is disabled. | Must | M02, M12 | NFR-SEC-04, FR-M12-03 | ST-MQTT-01 |
| SEC-309 | Broker ACL restricts each device to its own `farmtwin/v1/{device_id}/...` subtree; commands and backend topics are denied to other devices. | Must | M12 | FR-M12-03 | ST-MQTT-02 |
| SEC-310 | Telemetry, status, ACK, event and command topics are separate. The command topic is not retained. | Must | M12 | FR-M12-02 | ST-MQTT-03 |
| SEC-311 | Validate every incoming MQTT message: schema version, required fields, types, ranges. Enforce message size and per-device rate limits. | Must | M12 | FR-M12-05, NFR-SEC-05 | ST-MQTT-04 |
| SEC-312 | Prevent replay: `command_id` is single use with `issued_at` and `expires_at`; the ACK must match; telemetry `msg_id` duplicates are stored once. Only one active movement command per device. | Must | M06, M08, M12 | FR-M06-02, FR-M06-03, FR-M12-06 | ST-REPLAY-01 |
| SEC-313 | Use TLS on the broker for any network deployment that supports it. Localhost development traffic stays internal and is noted as a limited exception. | Should | M12 | NFR-SEC-04 | ST-MQTT-05 |
| SEC-314 | Broker credentials, device secrets and tokens never appear in frontend code, public files or logs. | Must | ALL | NFR-SEC-06 | ST-SECRET-01 |
| SEC-315 | On link loss the device stops actuators after its deadman timeout. The backend fails pending commands and blocks new actuator commands while the device is offline. | Must | M06, M08, M17 | FR-M17-04, NFR-REL-03 | ST-MQTT-06 |
| SEC-316 | Disabling a device revokes its broker credential or blocks its messages at the backend. | Must | M02, M12 | FR-M02-04 | ST-MQTT-07 |

## 5. ESP32 and hardware (SEC-317..324)

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-317 | Device credentials are per device and not hardcoded in a shared public source file. Provisioning method must be recorded before hardware use. | Must | M12, M17 | NFR-SEC-06 | ST-SECRET-02 |
| SEC-318 | Firmware validates every command: known type, allowed parameters, value ranges, sender identity, `expires_at`. Malformed, unknown or expired commands are rejected and logged, and an ACK with `rejected` is sent. | Must | M06, M08, M17 | FR-M06-03, FR-M12-05 | ST-FW-01 |
| SEC-319 | Firmware enforces safe limits independent of the backend: speed cap, pump maximum run time, allowed mode, obstacle stop. | Must | M06, M08, M17 | FR-M06-01, FR-M06-04, FR-M08-05 | ST-FW-02 |
| SEC-320 | Local safety does not depend on the dashboard or network: latching emergency stop in the actuator power path, master disconnect, obstacle stop, low-battery stop, tank-empty pump block. | Must | M17 | HR-02, HR-03, HR-06, FR-M17-01, FR-M17-02 | ST-ESTOP-01 |
| SEC-321 | Communication loss or command timeout must not leave motors or the pump running. The device stops and waits for a new explicit command. | Must | M06, M08, M17 | FR-M17-04 | ST-FW-03 |
| SEC-322 | No automatic resume of movement or pump after an emergency stop, timeout stop or safety stop. Resume needs an on-site reset and an explicit operator command. | Must | M17 | FR-M17-05, FR-M08-06 | ST-ESTOP-02 |
| SEC-323 | Assess secure boot, flash encryption and firmware signing against the selected ESP32 module and Arduino/ESP-IDF environment before any claim. If unsupported, record the risk and compensating controls. | Should | M17 | HR-01..HR-12, EXC-13 | ST-FW-04 |
| SEC-324 | Protect the electronics from casual access during operation. USB flashing is a maintenance action; the rover is powered down or actuators isolated while flashing. | Should | M17 | FT-DOC-32 | ST-FW-05 |

## 6. Database and API (SEC-325..334)

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-325 | Use SQLAlchemy parameterized queries only. No raw SQL built from strings with user input. | Must | ALL | NFR-SEC-05 | ST-DB-01 |
| SEC-326 | Validate every request with backend schemas: type, length, range, enum. Reject with a 4xx response and no state change. | Must | ALL | NFR-SEC-05 | ST-API-01 |
| SEC-327 | Enforce object access: a user can read or act on only permitted devices, alerts, results, and reports. Prevent IDOR by checking the object on every route. | Must | M02, M03, M14, M15, M19..M22 | FR-M14-05, NFR-SEC-03 | ST-API-02 |
| SEC-328 | Add database constraints: unique device ID, unique `command_id`, unique telemetry `msg_id` per device, not-null keys, foreign keys, value checks where possible. | Must | ALL | NFR-DATA-01, NFR-COMP-04 | ST-DB-02 |
| SEC-329 | Prevent duplicate processing: telemetry `msg_id` deduplication and a command state machine that ignores a second ACK or a late ACK. | Must | M12 | FR-M06-02, FR-M12-05, FR-M12-06 | ST-REPLAY-02 |
| SEC-330 | The SQLite file and backup copies are not in a web-served folder; access is limited to the process and the developer account. | Must | ALL | NFR-SEC-06 | ST-DB-03 |
| SEC-331 | Apply request size and rate limits to API routes, especially login, upload and command routes. Limits are set and tested; numbers are recorded only after measurement. | Should | M01, M06, M08, M19..M21 | NFR-SEC-07 | ST-RATE-01 |
| SEC-332 | Restrict CORS to the known dashboard origin. Do not use wildcard origin with credentials. | Must | ALL | NFR-SEC-03 | ST-API-05 |
| SEC-333 | WebSocket connections require a valid token before subscription, validate the origin, check the subscribed device permission and limit message size and count. | Must | M03, M11, M12 | FR-M12-07, NFR-SEC-03 | ST-API-04 |
| SEC-334 | Error responses do not expose stack traces, paths, SQL, secrets or internal identifiers. Detail goes to the server log only. | Must | ALL | NFR-SEC-05 | ST-API-03 |

## 7. AI and ML (SEC-335..341)

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-335 | Validate every uploaded image: type checked by file content, extension allowlist, size limit, safe stored name, stored outside the public web folder. Reject and log invalid files. | Must | M19, M20, M21 | FR-M19-01, NFR-SEC-07 | ST-UPLOAD-01 |
| SEC-336 | Treat images, filenames and model outputs as untrusted data: no shell execution, no HTML or script injection, escape all output in the browser. | Must | M19..M22 | NFR-SEC-05 | ST-UPLOAD-02 |
| SEC-337 | Protect datasets and model files: model folder is not web-served; each model has name, version and checksum; only registered versions load. | Must | M19..M22 | FR-M19-04, NFR-DATA-04 | ST-AI-01 |
| SEC-338 | Document dataset provenance and licence; prevent train/test leakage with fixed, recorded splits. | Must | M19..M21 | FT-DOC-37, FT-DOC-38 | ST-AI-02 |
| SEC-339 | Validate prediction inputs, enforce confidence thresholds and an abstain path, and record model version with each result. | Must | M19..M22 | FR-M19-03, FR-M20-04 | ST-AI-03 |
| SEC-340 | AI predictions never trigger chemical treatment, pump or motor commands. Advisory output needs verified evidence and human review. | Must | M21, M22 | FR-M22-04, FR-M22-05 | ST-AI-04 |
| SEC-341 | Predictions and uploaded images are accessible only to authenticated permitted roles and are not exposed by public URL. | Must | M19..M22 | SEC-327 | ST-UPLOAD-03 |

## 8. Digital Twin (SEC-342..345)

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-342 | The Twin shows state only from server events. No dashboard interface can set a sensor value or device state. | Must | M11 | FR-M11-04, NFR-DATA-01 | ST-API-06 |
| SEC-343 | The measured/simulated label is set by the sender (firmware = measured, simulator = simulated) and kept by the backend. The simulator cannot send `measured`; the browser cannot change the label. | Must | M11, M18 | FR-M18-01, NFR-USE-02 | ST-MQTT-08 |
| SEC-344 | Simulated mode cannot silently control physical hardware: the simulator uses its own device ID and broker credential; broker ACLs stop it publishing to the rover topic; backend commands go only to the selected device ID. | Must | M11, M12, M18 | FR-M12-03, SEC-308, SEC-309 | ST-MQTT-09 |
| SEC-345 | Movement and pump commands pass backend authorization (SEC-303), interlock checks and replay protection (SEC-312) before the Twin or controls show them as sent. | Must | M06, M08, M11 | FR-M06-05, FR-M17-02 | ST-API-07 |

## 9. Privacy (SEC-346..350)

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-346 | Collect only needed account data: username, password hash, role. No email or phone needed for the local release. | Should | M01 | — | ST-PRIV-01 |
| SEC-347 | GPS tracks and farm locations are sensitive: view access follows role and device permission, and no public map or link exists. | Must | M07, M14 | FR-M14-05 | ST-PRIV-02 |
| SEC-348 | Uploaded crop images keep only needed metadata; remove EXIF location data where tools permit. | Should | M19..M21 | SEC-335 | ST-PRIV-03 |
| SEC-349 | Data retention is configurable. Deletion needs an export or explicit confirmation. Administrator can delete user data. | Should | M01, M14, M16 | NFR-DATA-03 | ST-PRIV-04 |
| SEC-350 | No third-party tracker, analytics or external font or script call in the dashboard. Resources are local. | Must | ALL | NFR-REL-06, NFR-COMP-01 | ST-PRIV-05 |

## 10. Logging and monitoring (SEC-351..354)

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-351 | Log security events: login success and failure, lockout, logout, role or user change, device enable or disable, command rejections by interlock, settings change, safety events. | Must | M01, M02, M13, M16, M17 | FR-M17-06, FR-M16-04 | ST-API-08 |
| SEC-352 | Logs contain no passwords, tokens, secrets or full device credentials. Log access is limited. | Must | ALL | NFR-SEC-06 | ST-SECRET-03 |
| SEC-353 | Detect and alert on device disconnections and abnormal command bursts (rate over the configured limit). | Should | M12, M13 | FR-M13-02, SEC-311 | ST-RATE-02 |
| SEC-354 | All events use UTC. Safety and security logs are stored in the database or append-only file and are included in backups. | Should | M17 | NFR-REL-05 | ST-DB-04 |

## 11. Process, tools and release (SEC-355..360)

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-355 | Secrets live in an ignored env file or broker password file. Run a secret scan (Gitleaks) before each phase exit; record the report. | Must | ALL | NFR-SEC-06 | ST-SECRET-01 |
| SEC-356 | Pin Python dependencies. Run Bandit (Python static analysis) and pip-audit (dependency check) before each phase exit; record outputs. | Must | ALL | NFR-COMP-05 | ST-SAST-01, ST-DEP-01 |
| SEC-357 | Run security regression tests for changed modules before the phase exit and after each vulnerability fix. | Must | ALL | NFR-MAINT-01 | ST-REG-01 |
| SEC-358 | Take a database backup copy before migrations and before the demo; test restore and record the result. | Must | ALL | NFR-REL-01 | ST-BACKUP-01 |
| SEC-359 | Maintain the vulnerability register (findings, owner, fix, retest). A finding stays open until retest evidence exists. | Must | ALL | — | ST-REG-02 |
| SEC-360 | Do not deploy to production without explicit owner authorization. Record the acceptance review before any release. | Must | ALL | — | ST-REG-03 |

## 11A. SQLite database rules (SEC-361..363)

These controls cover the binding database rules DBR-01..DBR-10 in `03_System_Architecture/ADR-001-Technology-Stack.md`.

| ID | Requirement | Priority | Module | Links | Test ID |
|---|---|---|---|---|---|
| SEC-361 | Enable SQLite foreign-key enforcement (`PRAGMA foreign_keys=ON`) on every connection. Wrap multi-step state changes (command state, irrigation event, alert state) in transactions. | Must | ALL | DBR-03, DBR-04, NFR-DATA-01 | ST-DB-05 |
| SEC-362 | Handle concurrency with WAL journal mode and a busy timeout where suitable. Use a single-writer pattern and test concurrent read and write (telemetry ingest plus API requests) without lock errors or lost records. | Must | ALL | DBR-05, NFR-REL-01, NFR-PERF-02 | ST-DB-06 |
| SEC-363 | Define and enforce a retention and archival policy for high-volume telemetry. Deletion needs the export or confirmation rule (NFR-DATA-03). The policy is configurable, not hard-coded. | Should | M14, M16 | DBR-08, NFR-DATA-03, FR-M16-01 | ST-DB-07 |

## 12. Traceability

| Area | Controls | Main design file (planned) |
|---|---|---|
| Auth and authz | SEC-301..307 | 06_AUTHENTICATION_AND_AUTHORIZATION.md |
| API and WebSocket | SEC-325..334 | 07_API_AND_WEBSOCKET_SECURITY.md |
| MQTT and ESP32 | SEC-308..324 | 08_MQTT_AND_ESP32_SECURITY.md |
| Database | SEC-325..330, SEC-354, SEC-361..363 | 09_DATABASE_AND_DATA_SECURITY.md |
| AI | SEC-335..341 | 11_AI_AND_ML_SECURITY.md |
| Digital Twin | SEC-342..345 | 12_DIGITAL_TWIN_SECURITY.md |
| Hardware and physical safety | SEC-317..324 | 13_HARDWARE_AND_PHYSICAL_SAFETY.md |
| Privacy | SEC-346..350 | 14_PRIVACY_AND_DATA_PROTECTION.md |
| Process and tools | SEC-355..360 | 05_SECURITY_ARCHITECTURE.md, 10_SECRETS_AND_DEPENDENCY_MANAGEMENT.md |

## 13. Open items

| Ref | Item |
|---|---|
| DEC-012 | Password hash choice |
| DEC-013 | Tool set and scan timing |
| SEC-313, SEC-323 | TLS and secure boot feasibility need hardware and broker validation |
| Limits in SEC-302, SEC-331 | Values are set and tested for M01-M04 backend; production TLS and MQTT limits pending |
| BLK-01 | Resolved 2026-12-25; checklist text added and baseline controls mapped |
