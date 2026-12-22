"""Structured logging setup for M01.

Logs never receive passwords, password hashes, tokens, MFA secrets or
recovery codes. Call sites must pass only identifiers and event names.
"""

from __future__ import annotations

import logging
import re

_SECRET_PATTERN = re.compile(
    r"(?i)(password|passwd|secret|token|authorization|api[_-]?key|recovery[_-]?code)"
    r"\s*[:=]\s*\S+"
)


def redact(text: str) -> str:
    """Remove simple key=value secrets from a log line as a second layer."""
    return _SECRET_PATTERN.sub(r"\1=[REDACTED]", text)


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return redact(super().format(record))


def configure_logging(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(
        RedactingFormatter("%(asctime)sZ %(levelname)s %(name)s %(message)s")
    )
    root = logging.getLogger()
    if not root.handlers:
        root.addHandler(handler)
    root.setLevel(level)
