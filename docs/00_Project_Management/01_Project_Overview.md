# Project Overview

| Field | Value |
|---|---|
| Document ID | PLAN-PM-01 |
| Title | Project Overview |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-01 (DEC-014) |

## 1. Vision

A low-cost field rover that shows soil, crop and machine state in one place, supports safe automated irrigation, and gives crop advice that is honest about what AI can and cannot confirm.

## 2. System parts

| Part | Summary | Technology |
|---|---|---|
| Rover and sensors | 4 motors, 2 BTS7960 drivers, soil moisture, pH, DHT22, rain, GPS, ultrasonic, tank level, flow, pump and nozzles, 12V battery and solar (proposed, not purchased) | ESP32 DevKit V1, Arduino framework |
| Backend | Stores data, runs rules, sends commands, pushes live state | Python, FastAPI, SQLAlchemy, SQLite only (`FarmTwin.db`) |
| IoT link | Telemetry, status, ACK, events, commands | MQTT + Mosquitto, Paho-MQTT, WebSocket |
| AI service | Disease, pest, deficiency, fertilizer, advisory | Python, Colab training, local inference service (proposed) |
| Frontend | One responsive dashboard: live views, control, charts, map, 3D Twin | Next.js, React, TypeScript, CSS; Chart.js, Three.js, Leaflet |

## 3. Scope facts

- 22 modules M01..M22; 14 phases PH-01..PH-14; 7 crops (CR-SC, CR-PD, CR-GN, CR-TU, CR-CH, CR-JW, CR-TB).
- Database: SQLite only (ADR-001). Security-by-design is a mandatory acceptance requirement (BAS-09, SEC-001..SEC-363).
- Current status: documentation only. No application code. No hardware purchased. No test evidence.

## Sources and status

- Source: FT-DOC-01. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
