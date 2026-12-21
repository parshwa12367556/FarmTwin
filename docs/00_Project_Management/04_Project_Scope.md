# Project Scope

| Field | Value |
|---|---|
| Document ID | PLAN-PM-04 |
| Title | Project Scope |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-03, FT-DOC-08 (DEC-014) |

## In scope

| Area | Content |
|---|---|
| Frontend | Next.js, React, TypeScript, CSS; Chart.js, Three.js, Leaflet |
| Backend and data | Python, FastAPI, SQLAlchemy, SQLite only (`FarmTwin.db`, ADR-001) |
| IoT | MQTT + Mosquitto, Paho-MQTT, WebSocket live updates |
| Firmware | ESP32 Arduino framework (design and planned build in PH-13) |
| Sensors and actuators | Soil moisture, pH, DHT22, rain, GPS, ultrasonic, tank level, flow; motors; pump and nozzles |
| Power | 12V battery, solar panel, charge controller, converters, fuses and protection |
| AI | Disease, pest, deficiency, fertilizer, sourced advisory |
| Digital Twin | 3D rover view synchronized to state |
| Security | Security-by-design baseline SEC-001..SEC-363 with tests and evidence |

## Exclusions (summary of EXC-01..EXC-17 in FT-DOC-08)

No automatic chemical mixing or spraying. No autonomous navigation or path planning. No wheel odometry. No multi-rover fleet. No native mobile or desktop app. No yield or market prediction. No cloud hosting requirement. No live video streaming. No AI training on the laptop. No confirmed agronomic diagnosis. No RTK precision. No voice or regional-language UI. No OTA firmware update. No water treatment or fertilizer injection. No weather forecast integration. No auto-resume after E-stop. No crops beyond the seven.

## Key clarifications

- Fertilizer advice from soil test data, crop and growth stage: in scope. Crop name alone is rejected.
- Pesticide dose from image: out of scope. Advisory text from verified sources is in scope, with warnings.
- Crop identification from image: in scope, limited to the seven crops with confidence or abstain.
- Obstacle handling: stop only; the rover does not steer around obstacles.
- Irrigation fluid: clean water only.
- Digital Twin: state mirror with source labels; it does not measure the field.

## Sources and status

- Source: FT-DOC-03, FT-DOC-08. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
