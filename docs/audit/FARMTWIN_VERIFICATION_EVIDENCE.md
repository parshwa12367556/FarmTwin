# FarmTwin — Verification Evidence

**Audit Date:** 2026-12-31

---

## 1. Commands Executed & Actual Results

| # | Command | Result | Evidence / Notes |
|---|---|---|---|
| 1 | `git -C .\FarmTwin status -s; git -C .\FarmTwin log -n 5 --oneline` | Exit `0` | HEAD `6072929`; pre-existing uncommitted changes in `docs/`, `FarmMap.tsx`, `TwinView.tsx`, `styles.css`, `.gitleaksignore` preserved. |
| 2 | Safe metadata check of `backend/.env` | Exit `0` | `FT_ENVIRONMENT=development`, `FT_DATABASE_URL` scheme `postgresql+psycopg`, `FT_SECRET_KEY` set (`LEN=73`), `FT_ADMIN_PASSWORD` set (`LEN=20`), `FT_CORS_ORIGINS` includes `localhost:5173`. No secrets printed. |
| 3 | Safe metadata check of `frontend/.env.local` & `git check-ignore -v frontend/.env.local` | Exit `0` | `NEXT_PUBLIC_GEOAPIFY_API_KEY` set (`LEN=32`, non-placeholder, unquoted); ignored via `.gitignore:5:.env.local`. |
| 4 | `python -m alembic current` *(in `FarmTwin\backend`)* | Exit `0` | Connected via `PostgresqlImpl`; current revision: **`a8b4c2d9e1f3 (head)`**. |
| 5 | `npm.cmd --prefix .\FarmTwin\frontend run typecheck` (`tsc --noEmit`) | Exit `0` | **Passed** with zero TypeScript errors. |
| 6 | Live Geoapify API probe (executed earlier in session, key redacted) | Exit `0` | `osm-bright` tile: `200 image/png` (`46,221` B); `klokantech-basic` tile: `200 image/png` (`40,508` B); Geocode search (`Pune, Maharashtra, India`): `200 application/json` (`features=1`). |
| 7 | `python -m pytest tests --collect-only -q` *(in `FarmTwin\backend`)* | Exit `0` | **294 tests collected** across 44 files (`121` API, `45` database, `70` security, `58` unit). One `StarletteDeprecationWarning` (`httpx` vs `httpx2`). |
| 8 | `python -m pytest tests -q --tb=short` *(in `FarmTwin\backend`)* | **Canceled** | Started cleanly (`26+` passing dots, 0 failures seen before cancellation) — **not claimed as completed**. |
| 9 | Source search for `TabPFN|LSTM|YOLO|torch|tensorflow|keras|ultralytics|onnx` | Exit `0` | **0 matches** in non-markdown/non-vendor source files. |

> **Note:** `FarmTwin\backend\.venv\Scripts\python.exe` does **not** have `pytest` installed; system Python 3.12 (`C:\Users\patil\AppData\Local\Programs\Python\Python312\python.exe`) has `pytest 9.0.3`.

---

## 2. Backend Test Inventory (294 Collected Tests)

- **API (`121` tests across 15 files):**
  - `test_auth_api.py` (11), `test_extended_modules_api.py` (6), `test_m02_robots_devices_api.py` (7), `test_m03_dashboard_api.py` (7), `test_m03_dashboard_performance.py` (3), `test_m04_soil_api.py` (5), `test_m04_soil_performance.py` (3), `test_m05_environment_api.py` (5), `test_m05_environment_performance.py` (3), `test_m06_movement_api.py` (1), `test_m07_location_api.py` (19), `test_m07_location_realtime.py` (6), `test_m11_digital_twin_api.py` (24), `test_m11_digital_twin_realtime.py` (9), `test_users_roles_api.py` (6)
- **Database (`45` tests across 11 files):**
  - `test_backup_restore.py` (1), `test_backup_service.py` (4), `test_concurrency.py` (8), `test_database.py` (7), `test_m02_database.py` (5), `test_m03_dashboard_data_integrity.py` (4), `test_m04_soil_data_integrity.py` (5), `test_m05_environment_data_integrity.py` (5), `test_m06_movement_data_integrity.py` (2), `test_m07_location_data_integrity.py` (2), `test_overall_schema_integrity.py` (2)
- **Security (`70` tests across 10 files):**
  - `test_m02_security.py` (3), `test_m03_dashboard_security.py` (6), `test_m04_soil_security.py` (5), `test_m05_environment_security.py` (5), `test_m06_movement_security.py` (5), `test_m07_location_security.py` (10), `test_m11_digital_twin_security.py` (13), `test_password_reset_security.py` (6), `test_security.py` (13), `test_security_headers_and_proxy.py` (4)
- **Unit (`58` tests across 8 files):**
  - `test_core_security.py` (10), `test_m04_soil_unit.py` (5), `test_m05_environment_unit.py` (4), `test_m06_movement_unit.py` (4), `test_m07_location_unit.py` (11), `test_m11_digital_twin_unit.py` (15), `test_m12_mqtt_unit.py` (4), `test_permissions_and_sessions.py` (5)

---

## 3. Key Files Inspected

- **Backend:** `backend/app/main.py`, `backend/app/core/config.py`, `backend/app/core/security.py`, `backend/app/database/session.py`, `backend/app/models/location.py`, `backend/app/models/soil.py`, `backend/app/models/ai.py`, `backend/app/modules/m01_auth/router.py`, `backend/app/modules/m07_location/router.py`, `backend/app/modules/extended/router.py`, `backend/app/services/movement_transport.py`, `backend/app/services/backup_service.py`, `backend/tests/conftest.py`, `backend/migrations/versions/*.py`, `requirements.txt`.
- **Frontend:** `frontend/package.json`, `frontend/src/featureNames.ts`, `frontend/src/lib/geoapify.ts`, `frontend/src/components/FarmMap.tsx`, `frontend/src/components/BoundaryMapPicker.tsx`, `frontend/src/components/Dashboard.tsx`, `frontend/src/components/TwinView.tsx`, `frontend/src/components/SetupView.tsx`, `frontend/src/components/Login.tsx`, `frontend/src/components/ModuleShell.tsx`.
- **Security & Docs:** `SECURITY-REVIEW.md`, `CODEQL_WEAK_SENSITIVE_DATA_HASHING.md`, `.gitignore`.

---

## 4. Verification Limitations

1. **Full backend regression suite** (`pytest tests`) was canceled before completion; re-run it directly in your terminal (`python -m pytest tests -q` for SQLite, and with `FT_TEST_DATABASE_URL` set for PostgreSQL).
2. **ESLint & frontend automated tests** do not exist in `frontend/`.
3. **Production build (`next build`)** was skipped to avoid touching `.next` while the dev server runs.
4. **Interactive browser verification** of rendered Geoapify map tiles, responsive layouts, and console/network logs was not executed in this audit session.
5. **Physical hardware & external AI models** (TabPFN, LSTM, YOLO, ESP32, sensors, pumps, solar/battery) cannot be verified because they are not present or are deferred.
