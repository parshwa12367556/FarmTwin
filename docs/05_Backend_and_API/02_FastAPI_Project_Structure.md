# FastAPI Project Structure

| Field | Value |
|---|---|
| Document ID | PLAN-API-02 |
| Title | FastAPI Project Structure |
| Version | 0.2.0 |
| Status | Draft – for review |
| Date | 2026-12-21 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 0.1.0 | 2026-12-21 | Developer | Skeleton created |
| 0.2.0 | 2026-12-21 | Developer | Consolidated from FT-DOC-11 (DEC-014) |

## Proposed repository layout (backend)

```
backend/
├── app/
│   ├── main.py
│   ├── core/            # config, security, logging
│   ├── db/              # models, session, migrations
│   ├── integrations/    # mqtt_client, ws_manager, ai_client
│   ├── services/        # ingest, command, safety, irrigation, alert, state
│   └── modules/         # m01_auth ... m22_advisory (routers)
├── tests/
└── requirements.txt
```

## Rules

- Folders map one-to-one to module IDs M01..M22 (NFR-MAINT-02).
- Configuration and secrets come from `.env` variables (`FT_DB_URL`, `FT_SECRET_KEY`, `FT_MQTT_*`, `FT_AI_*`); the env file is ignored by git.
- Dependencies are pinned in `requirements.txt` (currently empty; PH-03/PH-04).
- Structure is a proposal; no code exists yet.

## Sources and status

- Source: FT-DOC-11. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
