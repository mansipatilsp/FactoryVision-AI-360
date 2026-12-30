"""Central API router mounted at `/api`."""

from fastapi import APIRouter

from app.api.v1.assembly import router as assembly_router
from app.api.v1.auth import router as auth_router
from app.api.v1.components import router as components_router
from app.api.v1.defects import router as defects_router
from app.api.v1.health import router as health_router
from app.api.v1.ml_and_sensors import (
    maintenance_router,
    predictions_router,
    sensors_router,
)
from app.api.v1.production import router as production_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(components_router)
api_router.include_router(assembly_router)
api_router.include_router(defects_router)
api_router.include_router(predictions_router)
api_router.include_router(maintenance_router)
api_router.include_router(sensors_router)
api_router.include_router(production_router)
