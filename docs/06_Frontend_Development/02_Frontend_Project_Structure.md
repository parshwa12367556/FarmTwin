# Frontend Project Structure

| Field | Value |
|---|---|
| Document ID | PLAN-FE-02 |
| Title | Frontend Project Structure |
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

## Proposed Next.js project layout

```
frontend/
├── app/                 # routes and pages per module view
├── components/          # panels, Twin, map, charts, shared UI
│   ├── twin/
│   ├── map/
│   └── charts/
├── lib/                 # api.ts, ws.ts, store.ts, types.ts
├── styles/              # CSS files
├── public/              # static assets, offline map tiles (later)
├── package.json
└── tsconfig.json
```

## Rules

- `lib/types.ts` mirrors the API schemas; keep in step with the backend schemas.
- Public env values only: `NEXT_PUBLIC_API_BASE`, `NEXT_PUBLIC_WS_URL`. Never a secret in `NEXT_PUBLIC_*`.
- Package versions are locked in the lockfile; `npm audit` runs at each gate (SEC-DEP).
- Structure is a proposal; no frontend code exists yet.

## Sources and status

- Source: FT-DOC-11. Full ID tables stay in the source until the merge is complete.
- This document is `Draft – for review`. Nothing is `Implemented` or `Tested`.
