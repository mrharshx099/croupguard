"""CropGuard FastAPI application entrypoint with scheduled farm risk checks."""

from contextlib import asynccontextmanager
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.core.exceptions import configure_safe_logging
from app.db.firebase_app import is_emulator_mode, is_firebase_configured
from app.db.firestore_repo import FirestoreRepository
from app.dependencies import get_leaf_inference_service
from app.models.schemas import HealthResponse
from app.routers import admin, farms, leaf, risk, rules, sensors, users
from app.services.assessment_service import run_scheduled_risk_checks
from app.services.leaf_inference import LeafInferenceService

logger = logging.getLogger(__name__)


def _scheduled_job() -> None:
    """Periodic job executed by APScheduler across all active farms."""
    if not is_firebase_configured():
        return
    try:
        summary = run_scheduled_risk_checks(FirestoreRepository())
        logger.info("Scheduled check finished: %s", summary)
    except Exception as exc:
        logger.warning("Scheduled check runner failed (%s).", type(exc).__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings = get_settings()
    leaf_service = get_leaf_inference_service()
    if leaf_service.is_model_loaded():
        logger.info("Leaf ONNX model loaded from %s.", leaf_service.active_model_dir)
    else:
        logger.warning(
            "Leaf ONNX model NOT loaded (checked %s); /leaf-analyze will return 'Coming soon'.",
            leaf_service.active_model_dir,
        )

    scheduler: BackgroundScheduler | None = None
    if settings.app_env != "test" and settings.scheduler_interval_minutes > 0:
        scheduler = BackgroundScheduler()
        scheduler.add_job(
            _scheduled_job,
            "interval",
            minutes=settings.scheduler_interval_minutes,
            id="cropguard_farm_risk_checks",
            replace_existing=True,
        )
        scheduler.start()
    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown(wait=False)


def create_app() -> FastAPI:
    """Build and configure the FastAPI application instance."""
    configure_safe_logging()
    app = FastAPI(
        title="CropGuard API",
        description=(
            "Multi-Parameter Predictive Disease Detection System for Crops "
            "Using AI, Weather, Soil and Insect Data"
        ),
        version="0.3.0",
        lifespan=lifespan,
    )

    settings = get_settings()
    allowed_origins = [
        origin.strip().rstrip("/")
        for origin in settings.cors_allowed_origins.split(",")
        if origin.strip()
    ]
    is_dev_env = settings.app_env.strip().lower() == "development"
    origin_regex = (
        r"https?://(localhost|127\.0\.0\.1)(:\d+)?" if is_dev_env else None
    )

    # Allow listed web origins always; allow localhost/127.0.0.1 only when APP_ENV=development.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_origin_regex=origin_regex,
        allow_credentials=True,
        allow_private_network=is_dev_env,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api_v1 = APIRouter(prefix="/api/v1")

    @api_v1.get("/health", response_model=HealthResponse, tags=["health"])
    def health_check(
        leaf_service: LeafInferenceService = Depends(get_leaf_inference_service),
    ) -> HealthResponse:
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
            modelLoaded=leaf_service.is_model_loaded(),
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
