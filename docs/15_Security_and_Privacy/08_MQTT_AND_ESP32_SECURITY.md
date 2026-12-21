# FarmTwin – MQTT and ESP32 Security Design

| Field | Value |
|---|---|
| Document ID | SEC-IOT |
| Title | MQTT and ESP32 Security Design |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial design (Stage A, item 11) |

## 1. Purpose and status

This is the Stage A design for MQTT broker, device, and ESP32 firmware security. Topic and payload detail is in FT-DOC-25 and FT-DOC-27 (Batch 4); firmware design is in FT-DOC-33 (Batch 5). **Design only. No firmware, broker configuration or hardware exists. No control is verified.**

## 2. Broker security configuration

| Item | Requirement | SEC | Status |
|---|---|---|---|
| Anonymous access | Disabled. Every client needs a username and password. | 308 | Proposed design |
| Accounts | One backend account, one account per device (rover and each simulator device have separate IDs). | 308, 344 | Proposed design |
| Password file | Broker password file stored locally, readable only by the broker service; not in git or docs. | 314 | Proposed design |
| Bind address | localhost for development; LAN interface only with authentication on for hardware tests; never the public internet. | 308 | Proposed design |
| Topic ACL | Each device account can publish and subscribe only inside its own `farmtwin/v1/{device_id}/` subtree. Backend account can read all telemetry/status/ack/event topics and publish to all `cmd` topics. | 309 | Proposed design |
| Topic separation | Telemetry, status, ACK, event, command are separate topics. The command topic is not retained. | 310 | Proposed design |
| TLS | Use TLS for any network deployment that supports it. Localhost development traffic uses loopback only and is a recorded exception. | 313 | Should – To be verified |
| Message limits | Broker message size limit and per-device rate limits; backend repeats schema, size and rate checks. | 311 | Proposed design |
| Device disable | Disabling a device removes or blocks its broker account and the backend rejects its messages. | 316 | Proposed design |
| Logs | Broker connection and disconnect events logged; no passwords in logs. | 351 | Proposed design |

## 3. Topic permission table (baseline)

| Account | Telemetry, status, ack, event (`.../{id}/telemetry`, `/status`, `/ack`, `/event`) | Command (`.../{id}/cmd`) |
|---|---|---|
| Backend | Read all | Write all |
| Device X | Write and read only under its own `{X}` subtree | Read only own `{X}/cmd` |
| Simulator S | Write and read only under its own `{S}` subtree | Read only own `{S}/cmd` |
| Any device or simulator, other subtree | Deny | Deny |

A simulator can never publish to the rover topic and can never claim `measured` in a stored record (SEC-343, SEC-344).

## 4. Connection and authentication flow

```mermaid
flowchart LR
    D["Device X (firmware or simulator)"] -->|"CONNECT user=X, secret"| B["Broker: password check"]
    B -->|"invalid"| X1["Refuse connection, log event"]
    B -->|"valid"| C["Session opened; ACL for X applied"]
    C --> D
    D -->|"publish telemetry, status, ack, event"| A["ACL check: own subtree only"]
    A -->|"deny"| X2["Drop message, log, optional alert"]
    A -->|"allow"| T["Route to backend"]
    T -->|"command on X/cmd"| A2["ACL: backend account only"]
    A2 --> D
    D -->|"link lost"| L["Broker publishes last will: status offline, retained"]
```

Figure SEC-IOT-1: MQTT authentication and ACL flow. Source: `diagrams/SEC-IOT_Fig-1.mmd`. Controls: SEC-308, SEC-309, SEC-310, SEC-316.

## 5. Command validation on the device (ESP32 firmware)

| Check | Rule | On failure | SEC |
|---|---|---|---|
| Source | Command arrives on the device's own `cmd` topic from the backend account only | Ignore | 309, 318 |
| Syntax | Valid JSON matching the schema version | Reject, ACK `rejected`, log | 318 |
| Type | Known command type allowlist (move, stop, pump_on, pump_off, mode set, reset request) | Reject | 318 |
| Parameters | Each parameter has a range: speed within cap, run time within maximum, direction known | Reject | 318, 319 |
| Expiry | `expires_at` not passed; command not already used | Reject | 312, 318 |
| Device match | `device_id` equals own ID | Ignore | 318 |
| Replay | `command_id` single use; store recent IDs and reject repeats | Reject | 312 |
| Interlocks | E-stop off, battery above limit, obstacle clear, tank above minimum for pump, mode allows | Refuse with ACK `rejected` or stop | 319, 320 |
| Rate | Minimum gap between actuator commands; one active movement command | Refuse | 319 |

## 6. Safe operating limits and failure behaviour

| Item | Rule | SEC |
|---|---|---|
| Default state at boot | Motor PWM off, pump off. No motion or pump start from stored state. | 319 |
| Speed cap | Configured maximum; commands above it are rejected, not clamped silently | 319 |
| Pump maximum run time | Hard limit in firmware, independent of the backend | 319 |
| Obstacle stop | Ultrasonic distance below limit stops motors locally | 319, 320 |
| Low battery stop | Battery below limit stops actuators locally | 319, 320 |
| Deadman timeout | If no valid heartbeat or command within the timeout, stop actuators (ST-FW-03) | 315, 321 |
| Tank empty | Pump blocked when tank level is below minimum | 319, 320 |
| Emergency stop | Physical latching switch cuts actuator power in hardware; not dependent on firmware or network | 320 |
| Master disconnect | Removes battery power | 320 |
| No auto-resume | After E-stop, timeout stop or safety stop, the device stays stopped until an on-site reset and a new explicit command | 322 |
| ACK meaning | `accepted` or `executed` only after local checks pass; `rejected` with reason | 318 |

## 7. Device credentials

| Item | Rule | SEC |
|---|---|---|
| Uniqueness | One credential per device ID | 308 |
| Storage on device | Per-device provisioning, not a shared hardcoded production secret; method recorded before hardware use (e.g. per-device config file or provisioning step) | 317 |
| In the backend | Device secret stored protected and never shown again after creation; not sent to the browser | 314 |
| Rotation | Replace the device credential: create new, flash device, remove old from broker | 355 |
| Revocation | Disable device removes broker access and blocks messages | 316 |

## 8. Firmware platform security assessment (not yet claimed)

| Control | What to check | Current status |
|---|---|---|
| Secure boot | Does the selected ESP32 module and Arduino/ESP-IDF toolchain support secure boot? | NOT STARTED – To be verified (SEC-323, ST-FW-04) |
| Flash encryption | Support and key handling on the selected module | NOT STARTED – To be verified |
| Firmware signing | Support for signed images in the selected toolchain | NOT STARTED – To be verified |
| Over-the-air update | Not in scope (EXC-13). Firmware changes by USB cable with actuators isolated. | Approved baseline |
| Physical protection | Enclosure limits casual access; USB flashing is a maintenance action | NOT STARTED – Proposed design |
| Compensating controls if unsupported | Physical access control, no remote update path, network ACLs, monitoring | Proposed design |

Do not write "secure boot enabled" or "firmware signed" until the hardware and toolchain are checked and the test has evidence.

## 9. Threat coverage

| Threat | Answer |
|---|---|
| THR-05 replay | Expiry, single-use command ID, duplicate ACK ignore |
| THR-06 fake telemetry or fake `measured` | Per-device credentials, ACL, source label enforced by sender identity |
| THR-07 cross-topic use | ACL per device subtree |
| THR-08 anonymous broker access | Anonymous disabled, localhost bind, passwords required |
| THR-09 flood | Broker and backend size and rate limits |
| THR-17 simulator driving rover | Separate device ID and credential, ACL, backend target check |
| THR-20 link loss running actuators | Deadman timeout and safe stop |
| THR-21 E-stop bypass or resume | Hardware power cut, no auto-resume |
| THR-22 electrical damage | Hardware safety design (SEC-HW) |

## 10. Verification

Tests: ST-MQTT-01..09, ST-REPLAY-01..02, ST-FW-01..05, ST-ESTOP-01..02, ST-SECRET-02. All statuses: NOT STARTED. Hardware tests need assembled hardware; simulator checks run before hardware.

## 11. Open items

| Ref | Item |
|---|---|
| OQ-007 | Emergency stop wiring method |
| DEC-013 | Tool set and scan timing |
| SEC-323 | Secure boot, encryption and signing assessment after hardware selection |
| FT-DOC-25, 27, 30, 33 | Exact payloads, pins and firmware design (Batch 4 and 5) |
