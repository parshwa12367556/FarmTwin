# FarmTwin – Privacy and Data Protection Design

| Field | Value |
|---|---|
| Document ID | SEC-PRIV |
| Title | Privacy and Data Protection Design |
| Version | 0.1.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Initial design (security addendum) |

## 1. Purpose and status

This document covers privacy for GPS data, farm location, accounts, uploaded crop images and telemetry. **Design only. No system exists and no personal data is collected yet.**

## 2. Data inventory

| Data | Class | Purpose | Stored in | Access | Retention |
|---|---|---|---|---|---|
| Username, role | Personal (minimal) | Login and permissions | SQLite | Admin sees list; user sees own | Until admin deletes user |
| Password hash | Secret | Login | SQLite | Never shown | With user record |
| Device ID, name, type | Sensitive operational | Device management | SQLite | Authenticated users per permission | With device record |
| GPS latitude, longitude, track, accuracy | Sensitive operational | Map and track | SQLite | Authenticated users with device permission | Retention policy |
| Soil, weather, water, power telemetry | Internal | Monitoring and history | SQLite | Authenticated users | Retention policy with archival |
| Command and safety logs | Sensitive operational | Safety review and audit | SQLite | Authenticated users per permission | Kept; not deleted by retention |
| Uploaded crop images | User content | AI screening | Protected files + metadata in SQLite | Uploader and permitted roles | With result record; admin deletion |
| AI results (class, confidence, abstain, version) | Internal | Screening record | SQLite | Authenticated users | With result record |
| Config and secrets | Secret | System operation | Ignored env file, broker file | Developer only | Rotated as needed |
| Security log | Internal / sensitive | Audit | SQLite | Admin and developer | Kept |

No email, phone, address, payment or health data is collected in the first release.

## 3. Privacy rules

| ID | Rule | SEC |
|---|---|---|
| PR-01 | Collect only the minimum account data: username, password hash and role. | 346 |
| PR-02 | GPS and farm location are sensitive. View access follows role and device permission. No public map, share link or external map call sends coordinates to another service. Map tiles are local for the offline demo. | 347, 350 |
| PR-03 | Uploaded images keep only needed metadata; GPS EXIF location is stripped where tools permit; the UI shows a note when it cannot be stripped. | 348 |
| PR-04 | Crop images are reachable only through authenticated routes, never by a public file URL. | 341 |
| PR-05 | No third-party tracker, analytics, advertising or external font or script call in the dashboard. | 350 |
| PR-06 | Data stays local on the laptop and rover. No cloud processing occurs in the first release. | 347 |
| PR-07 | Exports include only requested data, with source labels and UTC time. Exported files are saved by the user; the system does not send them anywhere. | 327 |
| PR-08 | User data deletion: an administrator can delete a user; the account record is removed and past logs keep only anonymised event details. | 349 |
| PR-09 | Retention: telemetry deletion needs export or explicit confirmation (NFR-DATA-03); the policy is configurable. | 349, 363 |
| PR-10 | Privacy note in the user manual (FT-DOC-67, Batch 8) explains what is stored, why, who can see it and how to delete it. | — |
| PR-11 | Logs contain no passwords, tokens or full device secrets. | 352 |
| PR-12 | Dataset images follow dataset provenance and licence rules; no identifiable people or private places where avoidable. | 338, 348 |

## 4. Access summary

| Role | GPS and map | Crop images and AI results | User list | Security log |
|---|---|---|---|---|
| Viewer | View for permitted devices | No upload; view results if permitted | No | No |
| Operator | View for permitted devices | Upload and view own and permitted results | No | No |
| Agronomy Advisor | View where permitted | View results and advisory | No | No |
| Administrator | View for permitted devices | View and delete with request | Manage users | View with developer |

## 5. Threat coverage

| Threat | Answer |
|---|---|
| THR-23 GPS or image leak | Permission checks, protected storage, no public URL, no external tile call |
| THR-26 secret in logs | No secret logging rule and log review test |
| THR-11 malicious upload | Upload pipeline with safe stored names (SEC-AI) |
| THR-03 token leak | Short expiry, no token in logs or URL |

## 6. Verification

Tests: ST-PRIV-01..05, ST-API-02, ST-UPLOAD-03. Status: NOT STARTED. Evidence format: `15_SECURITY_TEST_PLAN.md`.

## 7. Open items

| Ref | Item |
|---|---|
| Retention values | Set in PH-10 with the export path |
| FT-DOC-48 | Privacy and data protection plan (Batch 7) |
| FT-DOC-67 | User manual privacy note (Batch 8) |
