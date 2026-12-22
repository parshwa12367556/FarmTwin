"""Safe application errors and error codes for M01."""

from __future__ import annotations


class AppError(Exception):
    """Error with a safe public code. Detail stays in server-side context."""

    def __init__(
        self,
        status_code: int,
        error: str,
        *,
        headers: dict[str, str] | None = None,
        errors: list[dict[str, str]] | None = None,
    ) -> None:
        super().__init__(error)
        self.status_code = status_code
        self.error = error
        self.headers = headers or {}
        self.errors = errors


def validation_error(field: str, message: str) -> AppError:
    return AppError(
        422,
        "validation_error",
        errors=[{"field": field, "message": message}],
    )
