"""Structured JSON logging configuration with secret and payload redaction (ADR-007)."""

import logging
import sys
from collections.abc import MutableMapping
from typing import Any

import structlog

_SENSITIVE_KEY_TOKENS: tuple[str, ...] = (
    "api_key",
    "authorization",
    "credential",
    "database_url",
    "dsn",
    "password",
    "prompt_text",
    "raw_prompt",
    "raw_response",
    "response_text",
    "secret",
)


def _redact_sensitive_fields(
    _logger: Any,
    _method_name: str,
    event_dict: MutableMapping[str, Any],
) -> MutableMapping[str, Any]:
    """Redact credentials, DSNs, and raw prompt/response payloads before log emission."""
    for key in list(event_dict.keys()):
        lowered = key.lower()
        if any(token in lowered for token in _SENSITIVE_KEY_TOKENS):
            event_dict[key] = "[REDACTED]"
    return event_dict


def configure_logging(log_level: str = "INFO") -> None:
    """Configure stdlib and structlog for single-line JSON output to stdout."""
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=numeric_level,
        force=True,
    )

    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _redact_sensitive_fields,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(numeric_level),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=False,
    )


def get_logger(name: str) -> Any:
    """Return a lazy structlog logger proxy that honors runtime `configure_logging()`."""
    return structlog.get_logger(module=name)


# Ensure JSON formatting and redaction are active even before `create_app()` runs.
configure_logging()
