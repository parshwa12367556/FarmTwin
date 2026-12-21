# AI Model Testing

| Field | Value |
|---|---|
| Document ID | PLAN-QA-10 |
| Title | AI Model Testing |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from SEC-AI, SEC-TEST (DEC-014) |

## AI model and upload testing (planned)

| Test | Purpose | Expected result | Status |
|---|---|---|---|
| ST-AI-01 | Model integrity | Changed or unregistered model file not loaded; error shown; event logged | NOT STARTED |
| ST-AI-02 | Dataset leakage check | No test image in train set; licence and provenance recorded | NOT STARTED |
| ST-AI-03 | Prediction validation and abstain | Bad input 4xx; low confidence or unsupported crop returns abstain; model version stored | NOT STARTED |
| ST-AI-04 | No action from AI | No MQTT command or actuator change; advisory shows sources; chemical content shows warning | NOT STARTED |
| ST-UPLOAD-01 | Upload validation | Renamed text file, over-large image, path traversal name, empty file rejected; stored outside public path | NOT STARTED |
| ST-UPLOAD-02 | Untrusted output | Script-like filename and HTML label text escaped; no script runs | NOT STARTED |
| ST-UPLOAD-03 | Image access control | Foreign image or prediction refused; no public URL works | NOT STARTED |

## Model evaluation (Batch 6)

Evaluation metrics, thresholds and results are defined and recorded only from real training and test runs (FT-DOC-40, FT-DOC-54). No dataset facts or accuracy numbers are claimed here.

Status: NOT STARTED. AI tests need trained models and run at G-06/G-07.

## Sources and status

- Source: SEC-AI, SEC-TEST. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
