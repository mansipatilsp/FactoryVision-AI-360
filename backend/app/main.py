"""FastAPI entry point for FactoryVision AI 360 (Phase 1: Foundation)."""

from contextlib import asynccontextmanager
import logging
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger("factoryvision.main")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Log startup and graceful shutdown events."""
    logger.info(
        "Starting %s v%s (Phase %s | env=%s | low_ram_mode=%s)",
        settings.app_name,
        settings.app_version,
        settings.current_phase,
        settings.environment,
        settings.low_ram_mode,
    )
    yield
    logger.info("Shutting down %s", settings.app_name)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Modular AI-powered automobile manufacturing intelligence platform. "
            "Currently running Phase 1 (Foundation): health checks, system telemetry, "
            "and dataset readiness inspection."
        ),
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error. Check backend logs for details."},
        )

    application.include_router(api_router, prefix="/api")

    @application.get("/", tags=["Root"], summary="Service landing metadata")
    def root() -> dict:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "phase": settings.current_phase,
            "health": "/api/health",
            "system_status": "/api/system/status",
            "docs": "/docs",
        }

    return application


app = create_app()
