# FarmTwin — Pending Work and Blockers

**Audit Date:** 2026-12-31

---

## 1. Missing or Stubbed Implementation (High Priority)

1. **Real Report Data Export (`backend/app/modules/extended/router.py`, M15)**
   - `POST /api/v1/reports` writes only metadata (`report_type`, `generated_at`, `filter`, `row_count=1`) in CSV/JSON/PDF. It must query real soil, environment, irrigation, water, power, location, and alert records with farm/date filters.
2. **Real Historical Analytics Aggregation (`backend/app/modules/extended/router.py`, M14)**
   - `POST /api/v1/analytics/aggregates/rebuild` only stores the single *latest* reading per active device into the current hour bucket. It needs true hourly/daily min/max/avg/count aggregation over historical telemetry tables.
3. **Multiple Farms per Single User (`backend/app/models/location.py`, M07)**
   - `FarmBoundary` enforces `UniqueConstraint("user_id", name="uq_farm_boundaries_user")`, preventing a single farmer account from registering more than one farm. Requires a schema migration and service update if multi-farm per farmer is needed.
4. **Soil NPK Tracking (`backend/app/models/soil.py`, M04)**
   - Only moisture and pH exist. Nitrogen (N), Phosphorus (P), and Potassium (K) fields, calibration, thresholds, and UI inputs are not implemented.
5. **PostgreSQL Backup & Restore (`backend/app/services/backup_service.py`)**
   - Active database target is PostgreSQL (`a8b4c2d9e1f3`), but `backup_service.py` only implements SQLite online backup (`sqlite3`, `PRAGMA`, `-wal`/`-shm`). Needs `pg_dump`/`pg_restore` support and verification.
6. **Alert Rule Evaluation Engine & Notification Delivery (`extended/router.py`, M13)**
   - `alert_rules` is CRUD-only with no background evaluator automatically creating alerts when telemetry crosses thresholds.
   - Notifications stay `status="pending"` in-app; no email, SMS, or push provider is integrated.
7. **Irrigation Schedule Executor (`extended/router.py`, M08)**
   - `IrrigationSchedule` and `auto_mode_enabled` are persisted but no background worker executes schedules automatically.
8. **Power History Endpoint & Device-Auth Ingestion (M09 & M10)**
   - M09 (water) and M10 (power) ingestion endpoints require user permission (`devices:manage`) rather than device-secret authentication used by M04/M05/M06/M07.
   - M10 exposes `/latest` only; no time-series history endpoint exists.
9. **AI Image Upload Endpoint (M19–M22)**
   - `ai_uploaded_images` table exists in `backend/app/models/ai.py`, but no upload/quarantine endpoint is mounted in `extended/router.py`.

---

## 2. AI Model Dependencies (Waiting on Collaborator)

All three selected model families are **absent** from the repository (no model code, no weights, no datasets, no training scripts, no server-side inference):
- **TabPFN** — structured agricultural tabular predictions.
- **LSTM** — time-series forecasting (soil/environment/irrigation/power).
- **YOLO** — image-based crop, plant, weed, pest, and disease detection.

**Waiting on:** trained model artifacts, validated datasets, inference runtime packaging (PyTorch/ONNX/etc.), and accuracy/abstention threshold validation before replacing the metadata-only `POST /api/v1/ai/inferences` flow.

---

## 3. External Service Dependencies

- **Geoapify (Maps & Geocoding):** Key is configured in `frontend/.env.local` and live API probes succeeded (`HTTP 200`). Before public deployment, restrict `NEXT_PUBLIC_GEOAPIFY_API_KEY` by HTTP referrer/domain in Geoapify MyProjects and monitor free-tier quota (`403`/`429` handling is already implemented).
- **External Notification Provider (Email/SMS/Push):** Not selected or configured.
- **GitHub CodeQL Scan:** Authenticated scan on `main` still required to physically close the historical `py/weak-sensitive-data-hashing` alert (code remediation is complete per `CODEQL_WEAK_SENSITIVE_DATA_HASHING.md`).
- **Container / Deployment Config:** No `Dockerfile` or `docker-compose.yml` exists in the repository root.

---

## 4. Hardware Dependencies & Deferred Scope (IoT / MQTT)

Intentionally **deferred** per current project scope:
- **M12 MQTT broker** (`FT_MQTT_ENABLED=false` default; hidden from normal sidebar).
- **ESP32 physical firmware integration** (`esp32/` PlatformIO scaffold only; unverified against hardware).
- **Physical robot actuation** (M06 uses `NotIntegratedTransport`).
- **Physical irrigation pump/valve control** (M08 events remain `status="accepted"`).
- **Real physical soil, environment, GPS, water tank/flow, and solar/battery sensors.**

---

## 5. Testing & Verification Gaps

- **Full backend pytest suite** (294 collected tests across 44 files) was started but canceled before finishing; re-run offline against both SQLite and PostgreSQL (`FT_TEST_DATABASE_URL`) to obtain a fresh pass/fail baseline.
- **Frontend ESLint & unit/E2E tests:** No `lint` script, no ESLint config, and no frontend test files exist in `frontend/`.
- **Production build (`next build`):** Skipped during this audit so active dev server `.next` state was not disturbed.
- **Legacy SQLite `.db` files** (`backend/FarmTwin.db`, `backend/farmtwin_dev.db`, `backend/test_placeholder.db`) remain on disk and should be reviewed/archived once PostgreSQL cutover is signed off.
