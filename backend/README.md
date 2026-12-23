# FarmTwin Backend

FastAPI backend for FarmTwin. M01 Authentication and User Management is
implemented under `app/modules/m01_auth/`. Other modules are not implemented.

## Setup

```bash
cd backend
python -m pip install -r ../requirements.txt
cp ../.env.example .env   # then set FT_SECRET_KEY and FT_DATABASE_URL
python -m alembic upgrade head
python scripts/create_admin.py --username <name>
python -m uvicorn app.main:app --port 8000
```

- OpenAPI: `http://localhost:8000/docs` and `/openapi.json`
- API base path: `/api/v1`
- No default account or password exists. Use the setup script.
- Database: SQLite only (`FT_DATABASE_URL`). Foreign keys, WAL and busy
  timeout are applied on connections.
- Tests: `python -m pytest` (uses isolated temporary SQLite files).

M01 documentation is in `../docs/backend/M01_*.md`.

Note: the existing empty `backend/routes/` and `backend/services/` folders
from the initial scaffold were left unchanged; the approved layered structure
is under `backend/app/`.
