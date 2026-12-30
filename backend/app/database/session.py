"""PostgreSQL engine and session management.

PostgreSQL is the active database target (QueuePool with pre-ping). SQLite
support is retained strictly for documented historical migration tooling and
the isolated pytest fixtures; foreign keys and WAL are enabled per connection
there (SEC-361 / SEC-362). The browser, AI service and firmware never open this
database (SEC-330).
"""

from __future__ import annotations

import logging
from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import QueuePool

from app.core.config import get_settings

logger = logging.getLogger("farmtwin.database")


def make_engine(database_url: str, *, schema: str | None = None) -> Engine:
    settings = get_settings()
    if database_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False, "timeout": 30}
        engine = create_engine(database_url, connect_args=connect_args, future=True)

        @event.listens_for(engine, "connect")
        def _set_sqlite_pragmas(dbapi_connection, _connection_record) -> None:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA busy_timeout=5000")
            if database_url != "sqlite://":
                try:
                    cursor.execute("PRAGMA journal_mode=WAL")
                except Exception as exc:
                    logger.warning("WAL journal mode was not enabled: %s", exc)
            cursor.close()

        return engine

    if database_url.startswith("postgresql"):
        connect_args = {"options": f"-c search_path={schema},public"} if schema else {}
        return create_engine(
            database_url,
            connect_args=connect_args,
            poolclass=QueuePool,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_pool_max_overflow,
            pool_timeout=settings.db_pool_timeout,
            pool_recycle=settings.db_pool_recycle,
            pool_pre_ping=True,
            future=True,
        )

    raise ValueError("Only PostgreSQL and legacy SQLite URLs are supported (ADR-001 / DB-PG)")


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    return make_engine(get_settings().database_url)


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    db = get_session_factory()()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def reset_engine_cache() -> None:
    get_engine.cache_clear()
    get_session_factory.cache_clear()
