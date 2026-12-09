"""CropGuard FastAPI application entrypoint."""

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.core.exceptions import configure_safe_logging
from app.db.firebase_app import is_emulator_mode, is_firebase_configured
from app.models.schemas import HealthResponse
from app.routers import admin, farms, leaf, risk, rules, sensors, users


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    configure_safe_logging()
    settings = get_settings()
    app = FastAPI(
        title="CropGuard API",
        description=(
            "Multi-Parameter Predictive Disease Detection System for Crops "
            "Using AI, Weather, Soil and Insect Data"
        ),
        version="0.3.0",
    )

    # Allow Flutter Web (dev Chrome/Brave) and local tooling to call API
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_v1 = APIRouter(prefix="/api/v1")

    @api_v1.get("/health", response_model=HealthResponse, tags=["health"])
    def health_check() -> HealthResponse:
        """Liveness and configuration readiness check."""
        current_settings = get_settings()
        return HealthResponse(
            status="ok",
            service="cropguard-api",
            version="0.3.0",
            environment=current_settings.app_env,
            firebaseConfigured=is_firebase_configured(),
            openweatherConfigured=bool(current_settings.openweather_api_key.strip()),
            emulatorMode=is_emulator_mode(),
        )

    api_v1.include_router(users.router)
    api_v1.include_router(farms.router)
    api_v1.include_router(sensors.router)
    api_v1.include_router(risk.router)
    api_v1.include_router(leaf.router)
    api_v1.include_router(rules.router)
    api_v1.include_router(admin.router)

    app.include_router(api_v1)
    return app


app = create_app()
