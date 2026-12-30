# ADR-002 – PostgreSQL Database Target

| Field | Value |
|---|---|
| Document ID | ADR-002 |
| Title | PostgreSQL as the active FarmTwin database target |
| Version | 1.0.0 |
| Status | Approved |
| Date | 2026-12-30 |
| Owner | Individual Developer (Project Owner) |
| Applies to | FarmTwin – Smart Agricultural Rover |

## Revision history

| Version | Date | Author | Change |
|---|---|---|---|
| 1.0.0 | 2026-12-30 | Project Owner | Amend ADR-001 database clause: PostgreSQL becomes the active target; SQLite retained for legacy cutover and test fixtures |

## 1. Decision

FarmTwin uses **PostgreSQL** as the active database for development, test and production deployments. Alembic migrations target PostgreSQL and SQLite (for legacy migration and isolated test fixtures). MongoDB and other database systems remain excluded.

This amends ADR-001 Section 1, Section 3 (Database row), Section 4, and DBR-01/DBR-04/DBR-05. All other stack decisions in ADR-001 remain in force unless separately amended.

## 2. Context

- The existing SQLite database (`backend/FarmTwin.db`) holds the canonical historical data and must be migrated without loss of rows, IDs, timestamps or relationships.
- PostgreSQL provides server-side foreign-key enforcement, concurrent writers, partial unique indexes, `CITEXT` case-insensitive uniqueness and transactional DDL for online Alembic upgrades/downgrades.
- Separate PostgreSQL databases (`farmtwin`, `farmtwin_test`, optionally `farmtwin_dev`) give clean environment separation.
- The local single-developer, offline-demo constraint is preserved: PostgreSQL runs locally with environment-supplied credentials.

## 3. Implementation

| Area | Decision |
|---|---|
| Driver | `psycopg[binary]` with SQLAlchemy `postgresql+psycopg://` URLs |
| Environment | `FT_DATABASE_URL` and `FT_DB_POOL_*` in gitignored `backend/.env`; see `.env.example` |
| Pooling | `QueuePool` with `pool_pre_ping=True` for PostgreSQL; legacy SQLite engine branch retained for tests |
| Case-insensitive keys | `CaseInsensitiveString` TypeDecorator: `VARCHAR(n) COLLATE NOCASE` on SQLite, `CITEXT` on PostgreSQL (`CREATE EXTENSION IF NOT EXISTS citext`) |
| Migrations | Alembic revision `a8b4c2d9e1f3` (head); dialect-guarded `env.py`; online and offline `--sql` upgrade/downgrade |
| Append-only auth audit | PostgreSQL trigger function `ft_auth_audit_events_append_only()` blocking UPDATE/DELETE; SQLite triggers retained |
| Cutover | `backend/scripts/migrate_sqlite_to_postgres.py`: timestamped SQLite backup, FK-ordered row copy, seed reconciliation, constraint verification and sequence alignment |
| Testing | Pytest fixtures create isolated SQLite databases by default; `FT_TEST_DATABASE_URL` switches the suite to per-test PostgreSQL schemas |

## 4. Binding database rules (amended DBR-01..10)

| ID | Rule |
|---|---|
| DBR-01 | PostgreSQL is the active database; SQLite is retained only for legacy cutover and isolated tests. No MongoDB, MySQL or other databases. |
| DBR-02 | Use SQLAlchemy for database operations. |
| DBR-03 | Use foreign keys, indexes, constraints and transactions on both dialects. |
| DBR-04 | Enforce foreign keys (`PRAGMA foreign_keys=ON` on SQLite; native enforcement on PostgreSQL). |
| DBR-05 | Configure concurrency handling: WAL/busy timeout on SQLite; `QueuePool` and `pool_pre_ping` on PostgreSQL. |
| DBR-06 | Use Alembic for controlled schema upgrades and downgrades. |
| DBR-07 | Protect database credentials and backups; never commit `backend/.env` or database dumps. |
| DBR-08 | Define retention and archival policies for high-volume sensor telemetry. |
| DBR-09 | Never store passwords in plain text. |
| DBR-10 | Test backup restoration, migration integrity and constraint enforcement. |

## 5. Consequences

- `CITEXT` extension creation requires a database role permitted to run `CREATE EXTENSION`; `farmtwin_admin` is used locally.
- Alembic `--sql` offline output is dialect-specific and must be generated per target dialect.
- `backend/scripts/migrate_sqlite_to_postgres.py` is a one-way data cutover utility with a verified source backup; PostgreSQL-to-SQLite downgrade is not provided.
