"""Explicit domain and configuration exceptions (never masked with fake data)."""


class MissingConfigurationError(RuntimeError):
    """Raised when a required external key or credential is not configured."""


class ExternalServiceError(RuntimeError):
    """Raised when an upstream service (e.g., OpenWeatherMap) fails without fallback."""


class WeatherCacheExpiredError(ExternalServiceError):
    """Raised when cached weather is older than 24 hours and live refresh failed."""
