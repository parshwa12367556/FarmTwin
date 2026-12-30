"""Dialect-portable SQLAlchemy column types."""

from __future__ import annotations

from sqlalchemy import String
from sqlalchemy.dialects.postgresql import CITEXT
from sqlalchemy.types import TypeDecorator, TypeEngine


class CaseInsensitiveString(TypeDecorator):
    """Case-insensitive string with dialect-appropriate storage semantics.

    SQLite uses ``VARCHAR(n) COLLATE NOCASE``; PostgreSQL uses ``CITEXT``
    (enabled by the initial Alembic migration). This preserves case-insensitive
    uniqueness and equality lookups across both engines.
    """

    impl = String
    cache_ok = True

    def __init__(self, length: int, **kwargs) -> None:
        super().__init__(length=length, **kwargs)

    def load_dialect_impl(self, dialect) -> TypeEngine:
        if dialect.name == "postgresql":
            return dialect.type_descriptor(CITEXT())
        return dialect.type_descriptor(String(self.length, collation="NOCASE"))
