"""Shared Pydantic schema helpers."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict

from app.database.base import ensure_utc


def _to_utc(value: datetime) -> datetime:
    converted = ensure_utc(value)
    return converted if converted is not None else value


UtcDatetime = Annotated[datetime, AfterValidator(_to_utc)]


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class MessageResponse(BaseModel):
    message: str
