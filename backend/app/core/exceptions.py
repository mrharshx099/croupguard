"""Explicit domain and configuration exceptions and safe log/error sanitizers."""

import logging
import re

_URL_RE = re.compile(r"https?://[^\s'\"<>]+", re.IGNORECASE)
_SECRET_KV_RE = re.compile(
    r"(?i)\b(appid|api_key|apikey|device_key|key|token)=([^\s&'\"<>]+)"
)


def sanitize_error_message(message: str) -> str:
    """Strip upstream URLs and query secrets from error or log strings."""
    cleaned = _SECRET_KV_RE.sub(r"\1=[REDACTED]", message)
    cleaned = _URL_RE.sub("[upstream-redacted]", cleaned)
    return cleaned


class SanitizingLogFilter(logging.Filter):
    """Log filter ensuring secrets and upstream URLs never reach logs."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            rendered = record.getMessage()
            sanitized = sanitize_error_message(rendered)
            if sanitized != rendered:
                record.msg = sanitized
                record.args = ()
        except Exception:
            pass
        return True


def configure_safe_logging() -> None:
    """Suppress verbose HTTP client URL logs and attach SanitizingLogFilter."""
    for noisy in ("httpx", "httpcore", "httpcore.http11", "httpcore.connection"):
        logger = logging.getLogger(noisy)
        logger.setLevel(logging.WARNING)
    log_filter = SanitizingLogFilter()
    root_logger = logging.getLogger()
    if not any(isinstance(f, SanitizingLogFilter) for f in root_logger.filters):
        root_logger.addFilter(log_filter)
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access", "httpx", "httpcore"):
        logger = logging.getLogger(name)
        if not any(isinstance(f, SanitizingLogFilter) for f in logger.filters):
            logger.addFilter(log_filter)


class MissingConfigurationError(RuntimeError):
    """Raised when a required external key or credential is not configured."""


class ExternalServiceError(RuntimeError):
    """Raised when an upstream service (e.g., OpenWeatherMap) fails without fallback."""


class WeatherCacheExpiredError(ExternalServiceError):
    """Raised when cached weather is older than 24 hours and live refresh failed."""
