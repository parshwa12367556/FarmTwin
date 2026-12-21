# Firmware Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-FW-01 |
| Title | Firmware Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-10, FT-DOC-12, SEC-IOT (DEC-014) |

## Firmware architecture (planned, ESP32 Arduino framework)

| Part | Responsibility |
|---|---|
| Sensor task | Read soil moisture, pH, DHT22, rain, GPS, ultrasonic, tank level, flow; validate ranges |
| Telemetry task | Build schema v1 telemetry (source = `measured`) and publish on MQTT; heartbeat |
| Command handler | Subscribe own `cmd` topic; validate type, parameters, device ID, expiry, single-use ID; check interlocks; ACK accepted/executed/rejected |
| Actuator control | Motors through 2 x BTS7960 with speed cap; pump through relay/MOSFET with max run time |
| Safety monitor | Obstacle stop, low-battery stop, tank-empty block, deadman timeout, default outputs off, no auto-resume |
| Local E-stop | Hardware cuts actuator power; firmware reports state if sense input exists |

## Rules

- Firmware safety works without the backend or Wi-Fi.
- No shared hardcoded production secret; per-device credential provisioning method recorded before hardware use (SEC-317).
- Secure boot, flash encryption and signing: assessment only, not claimed (SEC-323, ST-FW-04).
- No OTA in scope (EXC-13); firmware update by USB with actuators isolated.
- Detailed tasks, libraries and GPIO: Batch 5 (FT-DOC-30, FT-DOC-33). No firmware exists yet.

## Sources and status

- Source: FT-DOC-10, FT-DOC-12, SEC-IOT. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
