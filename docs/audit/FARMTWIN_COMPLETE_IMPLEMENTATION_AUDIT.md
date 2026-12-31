# FarmTwin — Complete Implementation Audit

**Audit Date:** 2026-12-31  
**Repository:** `C:\Users\patil\OneDrive\Desktop\FarmTwin\FarmTwin`  
**Audit Type:** Read-only architecture, implementation, database, security, and verification audit (no features implemented, no business logic altered, no secrets exposed).

---

## 1. Architecture Overview

| Layer | Technology & Version | Location |
|---|---|---|
| **Backend API** | FastAPI `0.168.4`, Starlette `1.11.2`, Pydantic `2.10.4`, Uvicorn `0.34.0` (Python 3.12) | `backend/app/` |
| **ORM & Migrations** | SQLAlchemy `2.0.36`, Alembic `1.14.0`, `psycopg[binary] 3.3.10` | `backend/app/database/`, `backend/migrations/` |
| **Active Target Database** | PostgreSQL (`postgresql+psycopg`, Alembic head `a8b4c2d9e1f3` verified live) | `backend/.env` |
| **Legacy / Test Database** | SQLite (used by `backend/tests/conftest.py` by default unless `FT_TEST_DATABASE_URL` is set; legacy `FarmTwin.db` and `farmtwin_dev.db` still on disk) | `backend/*.db` |
| **Security & Auth** | Argon2id (`argon2-cffi 23.1.0`), `PyJWT 2.15.1` (HS256), `pyotp 2.9.0`, `cryptography 51.0.1` (Fernet + HKDF/HMAC-SHA-256) | `backend/app/core/security.py` |
| **Frontend** | Next.js `16.5.3`, React `19.0.0`, TypeScript `5.7.3` | `frontend/` |
| **Mapping & GIS** | Leaflet `1.9.4`, `@geoman-io/leaflet-geoman-free 2.20.10`, Geoapify tile/autocomplete/places APIs | `frontend/src/components/FarmMap.tsx`, `frontend/src/lib/geoapify.ts` |
| **IoT / MQTT** | `paho-mqtt 2.1.0` (`FT_MQTT_ENABLED=false` default; deferred) | `backend/app/services/mqtt_service.py`, `esp32/` |
| **AI / ML** | Metadata-only SQLAlchemy tables (`ai_model_registry`, `ai_uploaded_images`, `ai_inference_results`, `ai_advisories`). **Zero TabPFN, LSTM, or YOLO model code or weights exist in the repo.** | `backend/app/models/ai.py`, `backend/app/modules/extended/router.py` |
| **Containerization / CI** | No `Dockerfile` or `docker-compose.yml` found at repo root. | — |

### Recent Git State
- HEAD: `6072929 feat: implement M11 digital twin backend schemas and services with frontend integration`
- Pre-existing uncommitted modifications preserved in:
  - `docs/02_System_Architecture/ADR-003_Geoapify_Leaflet_Maps.md`
  - `docs/14_Final_Report_and_Delivery/01_Project_Final_Report.md`
  - `docs/14_Final_Report_and_Delivery/screenshots/` (updated + new screenshots)
  - `frontend/src/components/FarmMap.tsx`, `frontend/src/components/TwinView.tsx`, `frontend/src/styles.css`
  - Untracked: `.gitleaksignore`

---

## 2. Feature-by-Feature Implementation Audit

### A. User & Access Management (M01)
- **Status:** `IMPLEMENTED, NOT FULLY VERIFIED` *(full pytest suite canceled prior to completion; code and security architecture inspected directly)*
- **What exists:**
  - Login, logout, refresh token rotation, password change, forgot/reset password, `/auth/me`, session listing/revocation, MFA enroll/verify/disable (`backend/app/modules/m01_auth/router.py`).
  - Admin-managed user CRUD (`/users`, `/users/{user_id}/status`), role CRUD (`/roles`), permission catalog (`/permissions`).
  - **No public self-registration (`/auth/register`)**: intentional security design; accounts are provisioned by administrators.
  - Password hashing uses **Argon2id** (`time_cost=3, memory_cost=65536, parallelism=4`).
  - Refresh/reset/MFA recovery/device credential digests use **HKDF-derived HMAC-SHA-256** with constant-time comparison (`hmac.compare_digest`) and legacy SHA-256 fallback (`backend/app/core/security.py`).
  - MFA secrets encrypted with Fernet (`HKDF`-derived key).
  - Rate limiting and account lockout configured via `FT_MAX_FAILED_LOGINS`, `FT_LOCKOUT_MINUTES`, `FT_LOGIN_RATE_LIMIT_PER_MINUTE` (`backend/app/core/config.py`).
  - Frontend: `Login.tsx`, `FM01_AuthUsers.tsx`, centralized naming in `frontend/src/featureNames.ts`.

### B. Farm Management & Boundaries (M07)
- **Status:** `PARTIALLY IMPLEMENTED`
- **What exists:**
  - `FarmBoundary`, `FarmBoundaryRevision`, `FarmZone`, `RobotLocation`, `SensorPosition` models (`backend/app/models/location.py`).
  - Stores `farm_name`, `utara_number` (7/12 land record number), `boundary_json`, `area_sqm`, `area_acres`, `status` (`draft`/`verified`), `revision`.
  - Full CRUD + verify/history routes in `backend/app/modules/m07_location/router.py` (create, get, patch, delete boundary; create, get, patch, delete zones; sensor position upsert/get; `/farms/map`, `/farms/location/stream`).
  - Frontend `SetupView.tsx` + `BoundaryMapPicker.tsx` (wraps `FarmMap.tsx`) supports drawing polygons, entering coordinates, editing Utara number, and saving revisions.
- **Key Gap:**
  - **`UniqueConstraint("user_id", name="uq_farm_boundaries_user")`** on `farm_boundaries` restricts **each user account to a single farm boundary**. Administrators can view multiple users' farms, but a single farmer account cannot register multiple separate farms.

### C. Farm Dashboard (M03)
- **Status:** `IMPLEMENTED, NOT FULLY VERIFIED`
- **What exists:**
  - 12 read endpoints in `backend/app/modules/m03_dashboard/router.py`.
  - `frontend/src/components/Dashboard.tsx` loads summary, farm/robot/device/soil/env/location/alerts/boundary via `Promise.allSettled`, with loading, empty, error states and `featureLabel()` mapping.

### D. Soil Health Monitoring (M04)
- **Status:** `PARTIALLY IMPLEMENTED`
- **What exists:**
  - `SoilReading`, `SoilCalibration`, `SoilThreshold`, `CropSoilProfile` models (`backend/app/models/soil.py`).
  - Raw + calibrated **moisture** and **pH**, calibration slope/offset, per-device thresholds, freshness status (`fresh`/`stale`/`no_data`/`disabled`), replay protection (`uq_soil_reading_device_message`).
  - 7 seeded crop profiles (`CR-SC` Sugarcane, `CR-PD` Paddy, `CR-GN` Groundnut, `CR-TU` Turmeric, `CR-CH` Chilli, `CR-JW` Jowar, `CR-TB` Tobacco) with thresholds intentionally unset until configured.
  - 9 REST endpoints in `backend/app/modules/m04_soil/router.py` + `frontend/src/modules/FM04_Soil.tsx`.
- **Key Gap:**
  - **NPK (Nitrogen, Phosphorus, Potassium)** fields and endpoints are **not implemented** anywhere in `SoilReading` or the M04 API.

### E. Environmental Monitoring (M05)
- **Status:** `IMPLEMENTED, NOT FULLY VERIFIED`
- **What exists:**
  - 5 REST endpoints in `backend/app/modules/m05_environment/router.py`, `EnvironmentReading` model, freshness tracking, per-device thresholds, `frontend/src/modules/FM05_Environment.tsx`.

### F. Robot Management & Movement Control (M02 & M06)
- **Status:** `PARTIALLY IMPLEMENTED` *(software command handling exists; physical dispatch is deferred)*
- **What exists:**
  - M02: 25 endpoints for robot/device CRUD, credentials, associations, heartbeats, status (`backend/app/modules/m02_devices/router.py`).
  - M06: 9 endpoints for movement commands, stop, emergency stop, reset, history (`backend/app/modules/m06_movement/router.py`).
  - Command transport boundary in `backend/app/services/movement_transport.py` explicitly defaults to **`NotIntegratedTransport`**, recording commands without claiming delivery to physical ESP32 hardware.
- **Hardware Gap:** Physical robot actuation and ESP32 communication depend on deferred MQTT/IoT integration (`M12`).

### G. GPS & Farm Mapping (M07 + Geoapify + Leaflet)
- **Status:** `VERIFIED PASS` *(code, APIs, and TypeScript verified; visual browser tile inspection was not executed in this audit session)*
- **What exists:**
  - Active map component: `frontend/src/components/FarmMap.tsx` (used by both `BoundaryMapPicker.tsx` in `SetupView.tsx` and `TwinView.tsx`).
  - Geoapify client: `frontend/src/lib/geoapify.ts` supports `osm-bright`, `klokantech-basic`, and `osm-carto` labeled tiles, Geoapify Autocomplete (debounced, cancellable, cached, rate-limited), Places nearby lookup, coordinate parsing, proper attribution (`Powered by Geoapify | © OpenMapTiles © OpenStreetMap contributors`), and 403/429/network error handling.
  - Geoman (`@geoman-io/leaflet-geoman-free 2.20.10`) polygon drawing with self-intersection disabled, draggable numbered vertices, GeoJSON overlays for saved boundary/zones/sensors/robots/history/farms, and browser geolocation (`navigator.geolocation`).
  - Direct live API probes (earlier in this conversation) returned `HTTP 200` for Geoapify Tile APIs (`osm-bright`, `klokantech-basic`) and Geocoding API (`Pune, Maharashtra, India`).
  - `frontend/.env.local` exists (62 bytes, `NEXT_PUBLIC_GEOAPIFY_API_KEY` set, unquoted, 32 chars, not a placeholder) and is properly ignored by `.gitignore:5:.env.local`.

### H. Digital Twin (M11)
- **Status:** `IMPLEMENTED, NOT FULLY VERIFIED`
- **What exists:**
  - 7 read-only endpoints in `backend/app/modules/m11_digital_twin/router.py`.
  - Real-time SSE stream (`GET /api/v1/farms/location/stream` and Digital Twin SSE stream) with configurable refresh (`FT_DIGITAL_TWIN_STREAM_REFRESH_SECONDS=30`).
  - Frontend `TwinView.tsx` supports `3D scene` (`TwinScene3D.tsx`), `Split (3D + GIS)`, and `2D GIS` (`FarmMap.tsx`) modes, layer toggles, inspector panel, connected service chips (friendly names via `featureLabel()`), and event log. Read-only by design.

### I. Irrigation & Water Management (M08 & M09)
- **Status:** `PARTIALLY IMPLEMENTED` *(software persistence only; no physical pump or scheduler)*
- **What exists:**
  - M08 (`extended/router.py`): events, schedules CRUD, settings GET/PUT. Includes real server-side safety guards before irrigation `start`/`auto_start` (`device_offline`, `stopped_safety`, `stale_water_reading`, `low_tank_level`, `rain_lockout`, `duplicate_irrigation_request`).
  - M09 (`extended/router.py`): tank readings, flow readings, latest status, thresholds.
- **Key Gaps:**
  - **No background scheduler** executes `IrrigationSchedule` rows or `auto_mode_enabled`.
  - **No physical pump dispatch** (events remain `status="accepted"`).
  - M09 tank/flow ingestion requires user auth (`devices:manage`) rather than device-secret hardware auth.

### J. Solar & Power Management (M10)
- **Status:** `PARTIALLY IMPLEMENTED`
- **What exists:**
  - `POST /power/devices/{device_id}/readings`, `GET /power/devices/{device_id}/latest`, `PUT /power/devices/{device_id}/thresholds` in `extended/router.py`, plus `FM10_Power.tsx`.
- **Key Gaps:**
  - Ingestion requires user auth (`devices:manage`), not device-secret hardware auth.
  - No historical trend endpoint for power readings (only `/latest`).

### K. Alerts & Notifications (M13 & M17)
- **Status:** `PARTIALLY IMPLEMENTED`
- **What exists:**
  - Alerts CRUD/acknowledge/clear, alert rules CRUD, in-app notifications list/mark-read, and safety fault create/list/resolve (`extended/router.py`), plus `FM13_Alerts.tsx` and `FM17_Safety.tsx`.
  - Authorization filtering added per `SECURITY-REVIEW.md` so non-admins only see/mutate records inside their assignment scope.
- **Key Gaps:**
  - **No background rule evaluator** automatically triggers alerts from `alert_rules`.
  - **No external notification delivery provider** (email, SMS, push, webhook); notifications stay `status="pending"` in-app DB rows.

### L. Analytics & Reports (M14 & M15)
- **Status:** `PARTIALLY IMPLEMENTED`
- **What exists:**
  - M14: `GET /analytics/aggregates`, `POST /analytics/aggregates/rebuild`, retention policy GET/PUT (`extended/router.py`), `FM14_Analytics.tsx`.
  - M15: `POST /reports`, `GET /reports`, `GET /reports/{report_uid}/download` generating JSON/CSV/PDF files with SHA-256 checksums (`extended/router.py`), `FM15_Reports.tsx`.
- **Key Gaps (real functional stubs):**
  - **`POST /analytics/aggregates/rebuild`** only snapshots the single *latest* reading per active device into the current hour's bucket (`sample_count = max(existing, 1)`) instead of computing real min/max/avg over historical time ranges.
  - **`POST /reports`** generates a **metadata-only stub file** containing `report_type`, `generated_at`, and `filter` (`row_count = 1`) — it does **not** query or export real telemetry/alert/irrigation data.

### M. AI & Crop Intelligence (M19–M22)
- **Status:** `NOT IMPLEMENTED` *(metadata CRUD shell only; awaiting external AI models)*
- **Target Architecture Check:**
  - **TabPFN** (structured agricultural data): **0** source files, **0** imports, **0** trained artifacts.
  - **LSTM** (time-series forecasting): **0** source files, **0** imports, **0** trained artifacts.
  - **YOLO** (image-based crop/plant/weed/pest/disease detection): **0** source files, **0** imports, **0** trained artifacts.
  - **Datasets / training / server-side inference:** None present in the repository.
- **What exists:**
  - Metadata tables (`ai_model_registry`, `ai_uploaded_images`, `ai_inference_results`, `ai_advisories` in `backend/app/models/ai.py`).
  - CRUD endpoints in `extended/router.py`: `GET/POST /ai/models`, `GET/POST /ai/inferences`, `GET/POST /ai/advisories`. `POST /ai/inferences` stores client-submitted labels/confidence (no model execution).
  - No image upload endpoint is exposed in `extended/router.py` despite `ai_uploaded_images` existing in the schema.
  - Frontend views (`AiModuleView.tsx`, `AiConfigs.ts`) wire to these metadata endpoints.

### N. IoT / MQTT & Firmware (M12)
- **Status:** `DEFERRED`
- `FT_MQTT_ENABLED=false` by default in `backend/app/core/config.py`.
- `MQTTService` exists (`backend/app/services/mqtt_service.py`), while `/integration/status` hardcodes `"mqtt": "not_integrated"`.
- Removed from normal sidebar navigation in `frontend/src/App.tsx`.
- `esp32/` contains PlatformIO skeleton (`platformio.ini`, `src/main.cpp`, `include/secrets.h.example`); physical hardware is not verified.

---

## 3. Database & Migration Audit
- **Target DB (PostgreSQL):** **Configured and migrated.** `backend/.env` uses `postgresql+psycopg`. Read-only `python -m alembic current` connected via `PostgresqlImpl` and confirmed head revision **`a8b4c2d9e1f3`**.
- **Migration Chain (7 revisions, linear):**
  1. `ef0620edcd78` — M01 auth initial schema (`down_revision=None`)
  2. `b8e4f1c2a9d7` — M02 robot/device management
  3. `c4d9a7e1f2b3` — M04 soil monitoring
  4. `d5e1b8f3a2c4` — M05 environment monitoring
  5. `e6f2c9a4b7d1` — M06 robot movement control
  6. `f7a3b9c1d2e4` — M07 GPS tracking & farm mapping
  7. `a8b4c2d9e1f3` — M08–M22 overall schema + backup audit log (**current head**)
- **Legacy SQLite remnants:**
  - `backend/FarmTwin.db` (`995,328` bytes), `backend/farmtwin_dev.db` (`995,328` bytes), `backend/test_placeholder.db` (`4,096` bytes) still exist locally.
  - `backend/tests/conftest.py` defaults to SQLite unless `FT_TEST_DATABASE_URL` is set to PostgreSQL.
  - **`backend/app/services/backup_service.py` is SQLite-only** (`sqlite3`, `PRAGMA integrity_check`, `-wal`/`-shm` sidecars) — PostgreSQL backup/restore (`pg_dump`/`pg_restore`) is **not implemented**.

---

## 4. Security Audit Summary
- **Strengths verified in code:**
  - Argon2id password hashing with strong policy (`min_length=12`, composition, history check, dummy hash timing mitigation).
  - HKDF-derived HMAC-SHA-256 for new opaque tokens and device credentials; `hmac.compare_digest` comparisons; Fernet-encrypted MFA secrets.
  - Strict Pydantic models (`extra="forbid"`), request body size limit middleware (including chunked bodies), security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Cache-Control: no-store`, `Permissions-Policy`, `COOP`, `CSP`, `HSTS` in prod/HTTPS), `TrustedHostMiddleware`, explicit CORS allow-list.
  - Assignment-aware authorization fixes documented in `SECURITY-REVIEW.md` are present in `extended/router.py` (`_ensure_mutation_object_access`, `_row_object_accessible`, `_accessible_device_ids`).
  - `frontend/.env.local` is properly gitignored (`.gitignore:5:.env.local`).
- **Remaining security considerations:**
  - Physical closure of the GitHub CodeQL `py/weak-sensitive-data-hashing` alert requires the authenticated CodeQL scan on `main` (per `CODEQL_WEAK_SENSITIVE_DATA_HASHING.md`).
  - Geoapify browser key (`NEXT_PUBLIC_GEOAPIFY_API_KEY`) is client-side by design; restrict it by HTTP referrer/domain in the Geoapify console before public deployment.
  - `FT_EXPOSE_RESET_TOKEN` defaults to `false` (good); keep `false` in shared/production environments.
  - `esp32/include/secrets.h` exists locally (ensure it stays gitignored — confirmed ignored by `.gitignore`).
