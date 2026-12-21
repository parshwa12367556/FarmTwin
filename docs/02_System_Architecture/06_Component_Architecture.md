# Component Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-ARCH-06 |
| Title | Component Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-09, FT-DOC-11, FT-DOC-19 (DEC-014) |

## Components (C-IDs)

| Component | Runs in | Responsibility |
|---|---|---|
| C-FW | ESP32 firmware | Sensors, movement, pump, interlocks, MQTT, ACK, events |
| C-SIM | Dev laptop Python | Schema-valid simulated telemetry, ACK, fault injection |
| C-BROKER | Mosquitto | Authenticate clients, ACL, route MQTT |
| C-MQTT | Backend | Subscribe telemetry/status/ack/event, publish commands |
| C-INGEST | Backend | Validate, normalize, store telemetry, update state |
| C-CMD | Backend | Create, publish, time out commands; track state |
| C-IRR | Backend | Threshold and manual irrigation rules with limits |
| C-SAFE | Backend | Refuse unsafe commands, record safety events, no auto-resume |
| C-ALERT | Backend | Threshold, fault and safety alerts with cooldown |
| C-STATE | Backend | Latest snapshot per device |
| C-WS | Backend | Broadcast live events to dashboard |
| C-AUTH | Backend | Login, tokens, roles |
| C-API | Backend | REST endpoints for all modules |
| C-DB | Backend | SQLAlchemy access to `FarmTwin.db` |
| C-AIREST | Backend | Call AI service, validate, store results |
| C-AISERV | AI service | Image classification and detection with abstain |
| C-FERT | AI service | Structured input validation, rule-based fertilizer advice |
| C-KB | AI service | Verified advisory entries by crop and issue |
| C-MODELS | AI service | Load models by name and version |
| C-WEB | Browser | Dashboard shell (Next.js pages) |
| C-DT | Browser | Three.js Twin view |
| C-MAP | Browser | Leaflet map, accuracy circle, track |
| C-CH | Browser | Chart.js charts |
| C-COLAB | Google Colab | Dataset checks and training (offline step) |

Dependency rule: C-API calls services, never C-MQTT directly; C-AIREST is the only path to the AI service; the AI service never writes the database; firmware safety works without the backend.

## Sources and status

- Source: FT-DOC-09, FT-DOC-11, FT-DOC-19. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
