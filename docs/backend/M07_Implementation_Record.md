# M07 Implementation Record

## Files created
- `backend/app/models/location.py`
- `backend/app/schemas/location.py`
- `backend/app/repositories/location_repo.py`
- `backend/app/services/location_service.py`
- `backend/app/modules/m07_location/router.py`
- `backend/migrations/versions/f7a3b9c1d2e4_m07_gps_tracking_farm_mapping.py`
- `backend/app/core/location_events.py`
- `backend/tests/unit/test_m07_location_unit.py`
- `backend/tests/api/test_m07_location_api.py`
- `backend/tests/security/test_m07_location_security.py`
- `backend/tests/database/test_m07_location_data_integrity.py`
- `docs/backend/M07_*.md` (7 files)

## Files removed
- `backend/app/core/events.py` (unused duplicate event bus)

## Files modified (including hardening pass)
- `backend/app/core/config.py` (added `location_*` settings)
- `backend/app/core/rate_limit.py` (added `location_ingest_rate_limiter` and `location_read_rate_limiter`)
- `backend/app/core/location_events.py` (per-robot authorization filtering and lossless `recent_events_since` cursor)
- `backend/app/main.py` (API version `0.7.0`, `/location` body size limit, docstring/description)
- `backend/app/repositories/device_repo.py` (added `get_devices_by_ids` batch lookup)
- `backend/app/repositories/location_repo.py` (deterministic ordering for sensor positions)
- `backend/app/services/location_service.py` (polygon collinear/non-consecutive duplicate checks, `change_reason` persistence, cross-farmer `farm_zone_id` fix when no farm boundary exists, `IntegrityError` -> 409 handling, `enforce_location_ingest_rate_limit`, configurable staleness timeout, UTC-safe sorting, robot-scoped event publishing)
- `backend/app/modules/m07_location/router.py` (clean imports, batch device lookups, `location_access`/`location_history_access` with rate limiting, client IP forwarding, `Path` bounds, `since`/`until` query params, lossless/filtered SSE stream with keepalive and disconnect check)
- `backend/app/services/dashboard_service.py` (UTC-safe freshness calculation in `get_location_overview`)
- `backend/app/services/audit_service.py`
- `backend/app/models/__init__.py`
- `backend/tests/conftest.py` (M07 env vars and rate-limiter/event-store resets)
- `backend/tests/api/test_m03_dashboard_api.py`
- `backend/tests/database/*_data_integrity.py`
- `.env.example` (documented `FT_LOCATION_*` variables)
- `backend/README.md` (updated implemented modules, settings, M07 overview and docs list)

## Status
M07 backend hardened and verified (193/193 backend tests passing; Bandit, Gitleaks worktree/history, and pip-audit `--no-deps` passing). Real-time transport pending M12 (interim SSE available with per-user robot filtering). Browser E2E and physical GPS hardware validation remain pending.
