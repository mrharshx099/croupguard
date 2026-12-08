"""CropGuard FastAPI application entrypoint."""

from fastapi import FastAPI

from app.config import get_settings
from app.models.schemas import HealthResponse


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    settings = get_settings()
    app = FastAPI(
        title="CropGuard API",
        description=(
            "Multi-Parameter Predictive Disease Detection System for Crops "
            "Using AI, Weather, Soil and Insect Data"
        ),
        version="0.1.0",
    )

    @app.get("/api/v1/health", response_model=HealthResponse, tags=["health"])
    def health_check() -> HealthResponse:
        """Liveness check for backend service."""
        return HealthResponse(
            status="ok",
            service="cropguard-api",
            version="0.1.0",
            environment=settings.app_env,
        )

    return app


app = create_app()
