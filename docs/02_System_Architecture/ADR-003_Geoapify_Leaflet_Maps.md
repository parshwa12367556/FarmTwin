# ADR-003 — Geoapify + Leaflet Real-World Map Upgrade

| Field | Value |
| --- | --- |
| Status | Approved for implementation (2026-12-31) |
| Supersedes | Custom Web Mercator Esri/OSM `<img>` tile picker in `frontend/src/components/BoundaryMapPicker.tsx` |
| Scope | M07 Add Farm GPS Boundary, FM07 GPS map context, FM11 Digital Twin 2D/split map |

## 1. Inspection findings and root cause

- `frontend/src/components/BoundaryMapPicker.tsx` renders a hand-rolled Web Mercator grid of `<img>` tiles. Default base was `https://server.arcgisonline.com/.../World_Imagery/...` (aerial imagery with little or no place/road labels); the alternative was bare `tile.openstreetmap.org` raster tiles with minimal zoom-dependent labels. There was no Geoapify tile style, no Places/Geocoding search, no Leaflet, no drawing library and no GeoJSON overlay layer.
- `frontend/src/components/SetupView.tsx` holds the exact required label **"Farm Utara Number (7/12 or Land Record Number)"** immediately after Farm name; that field and the two-step review/save workflow must be preserved verbatim.
- `frontend/package.json` had no mapping dependencies. The outer workspace `package.json` already contains `leaflet@^1.9.4`, `react-leaflet@^5.0.0` and `@types/leaflet@^1.9.23`; `@geoman-io/leaflet-geoman-free@2.20.10` (MIT, peer `leaflet@^1.2.0`) is available on npm.
- `backend/app/models/location.py` defines `UniqueConstraint("user_id", name="uq_farm_boundaries_user")`: one editable M07 `farm_boundaries` row per owner. `backend/app/services/digital_twin_service.py` exposes every authorized `farm_boundaries` row as a `farm_id` in `/api/v1/digital-twin/farms`, and `farm_zones` / `sensor_positions` / `robot_locations` are resolved strictly through that farm's authorization scope. PostgreSQL 19 is the active DB; no PostGIS extension is present or required.

## 2. Verified Geoapify facts (official docs + live key checks)

- Raster ZXY: `https://maps.geoapify.com/v1/tile/{style}/{z}/{x}/{y}.png?apiKey=...` (and `{y}@2x.png` for retina), `maxZoom: 20`. Styles confirmed via `style.json` to include zoom-dependent symbol/label layers: `osm-bright` (27 symbol layers: country/place/city/road/POI/housenumber), `klokantech-basic` (10 symbol layers), `osm-bright-grey`, `osm-carto` (classic OSM Carto raster).
- Autocomplete: `https://api.geoapify.com/v1/geocode/autocomplete?text=...&format=json&limit=6&apiKey=...` returns real addresses, localities/villages, cities, streets and amenities (`result_type`, `formatted`, `lat`, `lon`).
- Nearby places: `https://api.geoapify.com/v2/places?categories=...&filter=circle:lon,lat,radius&limit=...&apiKey=...` returns real OSM places/landmarks.
- Required attribution: `Powered by Geoapify | © OpenMapTiles © OpenStreetMap contributors` (OpenMapTiles omitted only for `osm-carto`).
- Free plan: 3,000 credits/day; 1 raster tile = 0.25 credits; 1 autocomplete/geocode/places call = 1 credit. API keys can be restricted by allowed HTTP referrers, origins, IP addresses and CORS in Geoapify MyProjects. `NEXT_PUBLIC_*` variables are visible in the browser bundle and are **not secrets**.

## 3. Architecture

1. **Dependencies** (added to `frontend/package.json`): `leaflet`, `@types/leaflet`, `@geoman-io/leaflet-geoman-free`; import Leaflet/Geoman CSS in `frontend/app/layout.tsx`; dynamically `import("leaflet")` inside client `useEffect` so SSR never touches `window`.
2. **`frontend/src/lib/geoapify.ts`** — style registry, tile URL builder (retina `@2x`, `maxZoom: 20`, attribution strings), debounced + cancellable autocomplete (300 ms debounce, ≥3 chars, AbortController, 400 ms min request spacing, small in-memory cache, explicit quota/key/error messages), coordinate parsing (`lat,lon`), and explicit nearby-places lookup. No unrestricted public Nominatim backend.
3. **`frontend/src/components/FarmMap.tsx`** — shared Geoapify + Leaflet + Geoman + GeoJSON component with two modes:
   - `draw` (M07 setup): click/tap polygon drawing, add/move/remove vertices, undo/clear, Geoman `allowSelfIntersection: false`, client-side closure/self-intersection/duplicate/zero-area pre-checks, backend-authoritative validation and area (m², hectares, acres), GPS capture with browser permission handling, jump-to-coordinates, review-before-save.
   - `view` (FM11 Digital Twin + selected-farm context): separate toggleable GeoJSON overlays for authorized farm locations, exact saved boundary, saved zones, registered sensor coordinates, real robot GPS (online/offline/stale with last update and accuracy), and optional GPS history; click overlays to inspect; fit selected farm.
   - Both modes include labeled basemap style switcher, zoom, current location, search (village/town/city/address/landmark/coordinate), clear/empty/error states, visible attribution, and explicit tile-failure/missing-key fallback notice without fake labels.
4. **Farm selection & authorization**: no schema migration and no PostGIS. The map's farm selector and header farm context use `api.twinFarms()` (authorized M07 `farm_boundaries` rows); admins can choose among all registered farms, owners see their own. Draft editing always writes to the caller's own M07 boundary via existing `/farms/boundary` endpoints with server-side polygon validation, area, revisions, audit events and SSE propagation. Multiple editable farms per single owner would require dropping `uq_farm_boundaries_user` and refactoring M07/M11 contracts and tests; explicitly deferred to avoid breaking guarantees.
5. **Digital Twin parity**: FM11's 2D/split views render `FarmMap` directly from `TwinState` (`state.farm.boundary`, `state.zones`, `state.sensors`, `state.robots`) and `history` — the same authoritative geometry/positions as M07, refreshed via existing REST/SSE. The existing SVG `TwinMap2D` remains for FM07 history inspection; no duplicate or synthesized boundaries/telemetry.
6. **Env & security**: add `.env.local` / `.env.*.local` to `.gitignore`; keep the existing local `frontend/.env.local` key out of git and never print it; add placeholder-only `frontend/.env.local.example` documenting browser visibility and referrer/origin restrictions. No backend `GEOAPIFY_API_KEY` proxy is needed; no server credentials in the browser bundle.
7. **Responsive & design system**: preserve exact `--ft-*` palette, 12 sidebar groups in exact order, 44×44px touch targets, safe-area insets and sticky review bar; keep Geoapify/OSM attribution visible at all breakpoints (remove the previous mobile `display: none`).

## 4. Verification plan

- `npm run typecheck`, `npm run build`; SQLite + PostgreSQL pytest (288 passed / 2 skipped baseline); Bandit and Gitleaks clean.
- Browser E2E on `http://localhost:5173`: real labeled tile loading (`tileload` > 0, `tileerror` = 0), visible attribution, zoom-dependent place/street labels, autocomplete/search selection moving/zooming map, style switching, GPS permission denial message, overlays and toggles, vertex drawing/move/remove/undo/clear, self-intersection/closure rejection, exact Utara label, review/save to `farmtwin_test`, FM11 identical geometry, and responsive matrix (no horizontal overflow, no undersized controls, no console errors).
- Honest evidence report: distinguish implementation, automated tests, Chromium emulation, and real GPS/hardware verification (deferred).
