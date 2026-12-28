"""FastAPI application factory for TokenPilot backend (TP-001 bootstrap)."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import Engine

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging, get_logger
from app.db.session import check_database_connection, create_db_engine
from app.schemas.system import CapabilitiesResponse, HealthResponse

logger = get_logger(__name__)


def create_app(
    settings: Settings | None = None,
    db_engine: Engine | None = None,
) -> FastAPI:
    """Build and configure the FastAPI application instance."""
    resolved_settings = settings or get_settings()
    configure_logging(resolved_settings.log_level)

    owns_engine = db_engine is None
    engine = db_engine or create_db_engine(resolved_settings.database_url)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "tokenpilot_backend_starting",
            app_env=resolved_settings.app_env,
            allow_raw_usage_payloads=resolved_settings.allow_raw_usage_payloads,
            tier2_guardrails_enabled=resolved_settings.enable_tier2_guardrails,
            live_provider_enabled=resolved_settings.enable_live_provider,
        )
        try:
            yield
        finally:
            if owns_engine:
                engine.dispose()
            logger.info("tokenpilot_backend_stopped", app_env=resolved_settings.app_env)

    application = FastAPI(
        title="TokenPilot API",
        version="0.1.0",
        description="Enterprise LLM FinOps & Optimization Platform — Phase 1 PoC API",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.cors_origins_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    @application.get("/health", response_model=HealthResponse, tags=["System"])
    def health() -> HealthResponse | JSONResponse:
        if not check_database_connection(engine):
            return JSONResponse(
                status_code=500,
                media_type="application/problem+json",
                content={
                    "type": "https://tokenpilot.internal/errors/internal-error",
                    "title": "Internal Server Error",
                    "status": 500,
                    "detail": "Database connectivity check failed.",
                    "instance": "/health",
                    "error_code": "INTERNAL_ERROR",
                },
            )
        return HealthResponse(
            status="ok",
            db_connected=True,
            timestamp_utc=datetime.now(UTC),
        )

    @application.get(
        "/api/v1/meta/capabilities",
        response_model=CapabilitiesResponse,
        tags=["System"],
    )
    def capabilities() -> CapabilitiesResponse:
        return CapabilitiesResponse(
            api_version="v1",
            allow_raw_usage_payloads=resolved_settings.allow_raw_usage_payloads,
            metadata_only_default=not resolved_settings.allow_raw_usage_payloads,
            tier2_guardrails_enabled=resolved_settings.enable_tier2_guardrails,
            live_provider_enabled=resolved_settings.enable_live_provider,
        )

    return application


app = create_app()
