"""Verified, lossless SQLite -> PostgreSQL data migration for FarmTwin.

Usage (from backend/):
    python scripts/migrate_sqlite_to_postgres.py --sqlite FarmTwin.db
    python scripts/migrate_sqlite_to_postgres.py --sqlite FarmTwin.db --replace

The utility:
  1. Checks SQLite integrity, foreign keys and Alembic head; checks PostgreSQL
     schema matches SQLAlchemy metadata (Alembic head required).
  2. Creates a timestamped backup copy of the source SQLite file before writing.
  3. Copies every row of every table in FK dependency order, preserving primary
     keys, timestamps (normalised to UTC), booleans, JSON text and nulls.
  4. Reconciles approved role/permission seeds with app.permissions.definitions
     (additive only; never deletes or alters a source row).
  5. Resets PostgreSQL identity sequences.
  6. Verifies source-row preservation column by column, plus PK/FK/unique/
     timestamp/boolean integrity on PostgreSQL. Exits non-zero on any mismatch.
"""

from __future__ import annotations

import argparse
import math
import os
import shutil
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

import sqlalchemy as sa  # noqa: E402
from sqlalchemy.dialects import postgresql  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.permissions.definitions import PERMISSION_DEFINITIONS, ROLE_PERMISSIONS  # noqa: E402
import app.models  # noqa: E401,F401  (register all models)

EXPECTED_HEAD = "a8b4c2d9e1f3"


def load_env_file() -> dict[str, str]:
    values: dict[str, str] = {}
    env_file = BACKEND_DIR / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                values[key.strip()] = val.strip().strip('"').strip("'")
    return values


def resolve_pg_url(args: argparse.Namespace) -> str:
    if args.dsn:
        return args.dsn
    env_values = load_env_file()
    base = env_values.get("FT_DATABASE_URL") or get_settings().database_url
    parts = urlsplit(base)
    if parts.scheme != "postgresql+psycopg":
        raise ValueError("FT_DATABASE_URL must be a postgresql+psycopg URL for migration")
    db_name = args.database or parts.path.lstrip("/")
    return urlunsplit((parts.scheme, parts.netloc, "/" + db_name, "", ""))


def sqlite_rows(path: Path) -> dict[str, list[dict[str, Any]]]:
    conn = sqlite3.connect(path)
    try:
        integrity = conn.execute("PRAGMA integrity_check").fetchall()
        if integrity != [("ok",)]:
            raise RuntimeError(f"SQLite integrity_check failed: {integrity}")
        fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()
        if fk_violations:
            raise RuntimeError(f"SQLite foreign_key_check failed: {fk_violations[:5]}")
        version = conn.execute("SELECT version_num FROM alembic_version").fetchall()
        if [r[0] for r in version] != [EXPECTED_HEAD]:
            raise RuntimeError(f"Unexpected SQLite Alembic version: {version} (expected {EXPECTED_HEAD})")
        conn.row_factory = sqlite3.Row
        data: dict[str, list[dict[str, Any]]] = {}
        for table in Base.metadata.sorted_tables:
            names = [c.name for c in table.columns]
            rows = conn.execute(
                'SELECT ' + ", ".join('"' + n + '"' for n in names) + ' FROM "' + table.name + '"'
            ).fetchall()
            data[table.name] = [dict(zip(names, tuple(r))) for r in rows]
        return data
    finally:
        conn.close()


def normalise_for_pg(table: sa.Table, row: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for col in table.columns:
        val = row[col.name]
        if val is None:
            result[col.name] = None
        elif isinstance(col.type, sa.Boolean):
            result[col.name] = bool(val)
        elif isinstance(col.type, sa.DateTime):
            if isinstance(val, str):
                dt = datetime.fromisoformat(val.replace("Z", "+00:00"))
            elif isinstance(val, datetime):
                dt = val
            else:
                raise TypeError(f"Unexpected datetime value in {table.name}.{col.name}: {val!r}")
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            result[col.name] = dt.astimezone(timezone.utc)
        else:
            result[col.name] = val
    return result


def values_equal(col: sa.Column, left: Any, right: Any) -> bool:
    if left is None or right is None:
        return left is None and right is None
    if isinstance(col.type, sa.Boolean):
        return bool(left) == bool(right)
    if isinstance(col.type, sa.DateTime):
        def as_utc(value: Any) -> datetime:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00")) if isinstance(value, str) else value
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc)
        return as_utc(left) == as_utc(right)
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return math.isclose(float(left), float(right), rel_tol=1e-9, abs_tol=1e-9)
    return left == right


def pg_snapshot(engine: sa.Engine) -> dict[str, list[dict[str, Any]]]:
    data: dict[str, list[dict[str, Any]]] = {}
    with engine.connect() as conn:
        for table in Base.metadata.sorted_tables:
            cols = ", ".join('"' + c.name + '"' for c in table.columns)
            rows = conn.execute(sa.text(f'SELECT {cols} FROM public."{table.name}"')).mappings().all()
            data[table.name] = [dict(r) for r in rows]
    return data


def verify_lossless(
    source: dict[str, list[dict[str, Any]]],
    target: dict[str, list[dict[str, Any]]],
) -> tuple[int, int]:
    """Every source row must appear verbatim in the PostgreSQL target."""
    matched = 0
    extra = 0
    for table in Base.metadata.sorted_tables:
        name = table.name
        src_rows = source[name]
        tgt_rows = target[name]
        cols = [c.name for c in table.columns]
        unmatched: list[int] = []
        used: set[int] = set()
        for src in src_rows:
            found = None
            for idx, tgt in enumerate(tgt_rows):
                if idx in used:
                    continue
                if all(values_equal(table.c[c], src[c], tgt[c]) for c in cols):
                    found = idx
                    break
            if found is None:
                unmatched.append(src.get("id") if "id" in src else -1)
            else:
                used.add(found)
                matched += 1
        if unmatched:
            raise AssertionError(
                f"Data loss in {name}: {len(unmatched)} source row(s) not found verbatim in PostgreSQL "
                f"(ids={unmatched[:10]})"
            )
        extra += len(tgt_rows) - len(used)
    return matched, extra


def verify_integrity(engine: sa.Engine) -> dict[str, Any]:
    report: dict[str, Any] = {"fk_violations": 0, "unique_violations": {}, "sequences": {}}
    with engine.connect() as conn:
        version = conn.execute(sa.text("SELECT version_num FROM alembic_version")).scalars().all()
        if version != [EXPECTED_HEAD]:
            raise AssertionError(f"PostgreSQL Alembic version mismatch: {version}")
        tables = conn.execute(
            sa.text("SELECT tablename FROM pg_tables WHERE schemaname='public'")
        ).scalars().all()
        expected_tables = {t.name for t in Base.metadata.sorted_tables} | {"alembic_version"}
        if set(tables) != expected_tables:
            raise AssertionError(f"Table set mismatch: missing={expected_tables - set(tables)}, extra={set(tables) - expected_tables}")

        # Foreign key verification for every declared FK constraint (single or composite).
        for table in Base.metadata.sorted_tables:
            for fk_constraint in table.foreign_key_constraints:
                child = table.alias("fk_child")
                parent = fk_constraint.referred_table.alias("fk_parent")
                elements = list(fk_constraint.elements)
                onclause = sa.and_(*(
                    child.c[fk.parent.name] == parent.c[fk.column.name]
                    for fk in elements
                ))
                null_checks = [child.c[fk.parent.name].is_(None) for fk in elements]
                parent_checks = [parent.c[fk.column.name].is_(None) for fk in elements]
                sql = sa.select(sa.func.count()).select_from(
                    sa.outerjoin(child, parent, onclause)
                ).where(sa.and_(
                    sa.not_(sa.or_(*null_checks)),
                    sa.and_(*parent_checks),
                ))
                violations = conn.execute(sql).scalar_one()
                if violations:
                    raise AssertionError(
                        f"FK violation: {table.name}.{fk_constraint.name}: {violations}"
                    )
                report["fk_violations"] += 1  # count of verified FK constraints

        # Unique constraint / unique index verification (including partial indexes).
        for table in Base.metadata.sorted_tables:
            checks: list[tuple[str, list[sa.Column], str | None]] = []
            for constraint in table.constraints:
                if isinstance(constraint, sa.UniqueConstraint):
                    checks.append((constraint.name or "", [table.c[c.name] for c in constraint.columns], None))
            for idx in table.indexes:
                if idx.unique:
                    where = idx.dialect_options.get("postgresql", {}).get("where")
                    predicate = str(where.compile(dialect=postgresql.dialect())) if where is not None else None
                    checks.append((idx.name, [table.c[c.name] for c in idx.columns], predicate))
            for name, columns, predicate in checks:
                stmt = (
                    sa.select(sa.func.count())
                    .select_from(
                        sa.select(*columns, sa.func.count().label("_n"))
                        .group_by(*columns)
                        .having(sa.func.count() > 1)
                        .subquery()
                    )
                )
                if predicate:
                    cols_sql = ", ".join('"' + c.name + '"' for c in columns)
                    raw = (
                        f'SELECT count(*) FROM (SELECT {cols_sql} FROM public."{table.name}" '
                        f'WHERE {predicate} GROUP BY {cols_sql} HAVING count(*) > 1) AS dup'
                    )
                    dups = conn.execute(sa.text(raw)).scalar_one()
                else:
                    dups = conn.execute(stmt).scalar_one()
                if dups:
                    raise AssertionError(f"Unique violation in {table.name}.{name}: {dups} duplicate group(s)")
                report["unique_violations"][f"{table.name}.{name}"] = 0

        # Sequence alignment.
        for table in Base.metadata.sorted_tables:
            if "id" not in table.c:
                continue
            seq = f"public.{table.name}_id_seq"
            exists = conn.execute(
                sa.text("SELECT EXISTS (SELECT 1 FROM pg_class WHERE relname=:n AND relkind='S')"),
                {"n": f"{table.name}_id_seq"},
            ).scalar_one()
            if not exists:
                continue
            max_id = conn.execute(sa.text(f'SELECT COALESCE(MAX(id), 0) FROM public."{table.name}"')).scalar_one()
            conn.execute(
                sa.text("SELECT setval(:seq, GREATEST(:max_id, 1), :called)"),
                {"seq": seq, "max_id": max_id, "called": max_id > 0},
            )
            last_value = conn.execute(sa.text(f"SELECT last_value FROM {seq}")).scalar_one()
            if max_id and last_value < max_id:
                raise AssertionError(f"Sequence {seq} behind max id {max_id}")
            report["sequences"][table.name] = {"max_id": max_id, "last_value": last_value}
        conn.commit()
    return report


def reconcile_seeds(engine: sa.Engine) -> list[str]:
    """Add any approved permissions/role mappings missing from the SQLite source."""
    added: list[str] = []
    permissions = Base.metadata.tables["permissions"]
    role_permissions = Base.metadata.tables["role_permissions"]
    roles = Base.metadata.tables["roles"]
    with engine.begin() as conn:
        existing = {
            row["name"]: row["id"]
            for row in conn.execute(sa.select(permissions.c.name, permissions.c.id)).mappings()
        }
        role_ids = {
            row["name"]: row["id"]
            for row in conn.execute(sa.select(roles.c.name, roles.c.id)).mappings()
        }
        next_perm_id = conn.execute(sa.select(sa.func.coalesce(sa.func.max(permissions.c.id), 0))).scalar_one() + 1
        now = datetime.now(timezone.utc)
        for definition in PERMISSION_DEFINITIONS:
            name = definition["name"]
            if name not in existing:
                conn.execute(
                    permissions.insert().values(
                        id=next_perm_id,
                        name=name,
                        resource=definition["resource"],
                        action=definition["action"],
                        description=definition["description"],
                        created_at=now,
                    )
                )
                existing[name] = next_perm_id
                next_perm_id += 1
                added.append(f"permission:{name}")
        for role_name, names in ROLE_PERMISSIONS.items():
            role_id = role_ids[role_name]
            for name in names:
                perm_id = existing[name]
                present = conn.execute(
                    sa.select(sa.func.count()).select_from(role_permissions).where(
                        role_permissions.c.role_id == role_id,
                        role_permissions.c.permission_id == perm_id,
                    )
                ).scalar_one()
                if not present:
                    conn.execute(
                        role_permissions.insert().values(
                            role_id=role_id, permission_id=perm_id, created_at=now
                        )
                    )
                    added.append(f"role_permission:{role_name}:{name}")
    return added


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqlite", type=Path, default=BACKEND_DIR / "FarmTwin.db")
    parser.add_argument("--database", default=None, help="PostgreSQL database name (default from FT_DATABASE_URL)")
    parser.add_argument("--dsn", default=None, help="Explicit PostgreSQL SQLAlchemy URL")
    parser.add_argument("--replace", action="store_true", help="Truncate target tables before migration")
    args = parser.parse_args()

    sqlite_path = args.sqlite.resolve()
    if not sqlite_path.exists():
        raise SystemExit(f"SQLite source not found: {sqlite_path}")
    pg_url = resolve_pg_url(args)
    if not pg_url.startswith("postgresql+psycopg"):
        raise SystemExit("Refusing to migrate to a non-PostgreSQL target")

    print(f"SQLite source: {sqlite_path}")
    print(f"PostgreSQL target: {urlsplit(pg_url).path.lstrip('/')} on {urlsplit(pg_url).hostname}")

    source_rows = sqlite_rows(sqlite_path)
    total_source = sum(len(rows) for rows in source_rows.values())
    print(f"SQLite integrity/head OK; {total_source} rows across {len(source_rows)} tables")

    # Backup the source before any write to PostgreSQL.
    backup_dir = BACKEND_DIR / "backups" / "sqlite_pre_migration" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(sqlite_path, backup_dir / sqlite_path.name)
    print(f"Source backup: {backup_dir / sqlite_path.name}")

    engine = sa.create_engine(pg_url, future=True)
    with engine.connect() as conn:
        version = conn.execute(sa.text("SELECT version_num FROM alembic_version")).scalars().all()
        if version != [EXPECTED_HEAD]:
            raise SystemExit(f"PostgreSQL target must be at Alembic head {EXPECTED_HEAD}, found {version}")
        if not args.replace:
            non_seed = sum(
                conn.execute(sa.text(f'SELECT count(*) FROM public."{t.name}"')).scalar_one()
                for t in Base.metadata.sorted_tables
                if t.name not in {"roles", "permissions", "role_permissions", "soil_crop_profiles",
                                 "system_settings", "retention_policies", "iot_broker_status"}
            )
            if non_seed:
                raise SystemExit("PostgreSQL target already contains application data; use --replace to cut over")

    with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(sa.text(f'TRUNCATE TABLE public."{table.name}" RESTART IDENTITY CASCADE'))
        for table in Base.metadata.sorted_tables:
            rows = source_rows[table.name]
            if rows:
                conn.execute(table.insert(), [normalise_for_pg(table, row) for row in rows])
        print("Copied all source rows in FK dependency order")

    added = reconcile_seeds(engine)
    report = verify_integrity(engine)
    pg_rows = pg_snapshot(engine)
    matched, extra = verify_lossless(source_rows, pg_rows)
    print(f"VERIFIED: {matched}/{total_source} source rows preserved verbatim; {extra} additive seed rows")
    print(f"VERIFIED: {report['fk_violations']} FK constraints checked, "
          f"{len(report['unique_violations'])} unique constraints/indexes checked, "
          f"{len(report['sequences'])} sequences aligned")
    if added:
        print("Additive seed reconciliation:", ", ".join(added))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
