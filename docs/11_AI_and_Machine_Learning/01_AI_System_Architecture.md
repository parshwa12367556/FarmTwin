# AI System Architecture

| Field | Value |
|---|---|
| Document ID | PLAN-AI-01 |
| Title | AI System Architecture |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-11, FT-DOC-15 (DEC-014) |

## AI system architecture

Five workstreams: disease classification (M19), pest detection with risk level (M20), nutrient deficiency classification (M21), structured fertilizer recommendation (M21), sourced advisory (M22).

| Part | Role |
|---|---|
| C-AIREST (backend) | Only path to AI service; validates response; stores result in SQLite with model version, confidence, abstain flag |
| C-AISERV | Image inference using models loaded by name and version |
| C-FERT | Deterministic rules; rejects crop-name-only or missing soil/growth-stage input |
| C-KB | Returns stored advisory entries with source citation and verification status; otherwise "not available" |
| C-MODELS | Model registry with name, version, checksum; only registered versions load |
| C-COLAB | Offline dataset checks and training; model files copied manually into protected folder |

## Endpoints (proposed)

`/v1/disease/predict`, `/v1/pest/detect`, `/v1/deficiency/predict`, `/v1/fertilizer/recommend`, `/v1/advisory/query`.

## Rules

- Every result shows confidence, abstain state (with reason) and limitation text.
- Upload validation pipeline: extension and content check, size and pixel limits, server-generated name, stored outside web root (SEC-AI).
- No AI output can trigger pump, motor or chemical action.
- No dataset facts, training metrics or model performance values are claimed before real runs.
- Training framework (DEC-002) and inference location (DEC-009) are pending.

Datasets and models: Batch 6 (FT-DOC-36..43).

## Sources and status

- Source: FT-DOC-11, FT-DOC-15. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
