"""SQLite engine and session management.

Foreign keys are enabled on every connection (SEC-361), WAL and a busy
timeout are applied where suitable (SEC-362). The browser, AI service and
firmware never open this database (SEC-330).
"""

from __future__ import annotations

import logging
from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

logger = logging.getLogger("farmtwin.database")


def make_engine(database_url: str) -> Engine:
    connect_args = {"check_same_thread": False, "timeout": 30}
    if not database_url.startswith("sqlite"):
        raise ValueError("Only SQLite is supported (ADR-001 / DBR-01)")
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
