"""Health check and real-time Phase 1 system inspection endpoints."""

from datetime import datetime, timezone
import os
import platform
import shutil
import sys
from typing import List

from fastapi import APIRouter
import psutil

from app.core.config import get_settings
from app.database.session import get_database_backend_name
from app.schemas.health import (
    DatasetDirectoryStatus,
    HardwareSnapshot,
    HealthResponse,
    ModuleReadiness,
    SystemStatusResponse,
)

router = APIRouter(tags=["System & Health"])

# Static registry mirroring the six planned AI modules and dataset policy.
# All modules remain "planned" until their respective phases are implemented.
MODULE_REGISTRY: List[ModuleReadiness] = [
    ModuleReadiness(
        id=1,
        key="component_recognition",
        name="AI Component Recognition",
        target_phase=2,
        status="active",
        dataset_dir="datasets/component_recognition",
        primary_data_sources="Roboflow Universe + Custom MacBook webcam images",
        data_disclaimer="Phase 2 API & UI active. Train custom YOLO weights in models/component_detection/best.pt for automotive parts.",
    ),
    ModuleReadiness(
        id=2,
        key="assembly_verification",
        name="Intelligent Assembly Verification",
        target_phase=3,
        status="active",
        dataset_dir="datasets/assembly_verification",
        primary_data_sources="Custom automotive assembly webcam captures",
        data_disclaimer="Phase 3 configurable rule engine active (PASS/FAIL, missing, excess, unexpected).",
    ),
    ModuleReadiness(
        id=3,
        key="defect_detection",
        name="Visual Defect Detection",
        target_phase=3,
        status="active",
        dataset_dir="datasets/defect_detection",
        primary_data_sources="MVTec AD, MVTec AD 2, KolektorSDD + custom samples",
        data_disclaimer="General industrial surface benchmarks — not exclusively automotive datasets. Train baseline or custom YOLO before inference.",
    ),
    ModuleReadiness(
        id=4,
        key="predictive_quality",
        name="Predictive Quality Analytics",
        target_phase=4,
        status="active",
        dataset_dir="datasets/predictive_quality",
        primary_data_sources="SECOM Manufacturing Dataset (UCI #179)",
        data_disclaimer="Semiconductor benchmark used as a transferable quality-prediction task — not automobile-specific data.",
    ),
    ModuleReadiness(
        id=5,
        key="predictive_maintenance",
        name="Predictive Maintenance",
        target_phase=4,
        status="active",
        dataset_dir="datasets/predictive_maintenance",
        primary_data_sources="AI4I 2020 Dataset (UCI #601) + Python sensor simulator",
        data_disclaimer="Sensor simulator produces synthetic demo readings, not live factory telemetry.",
    ),
    ModuleReadiness(
        id=6,
        key="production_intelligence",
        name="Production Intelligence & Decision Support",
        target_phase=6,
        status="active",
        dataset_dir="datasets/synthetic_sensor_data",
        primary_data_sources="SQLAlchemy DB records + real docs/reports/*.json ML benchmarks",
        data_disclaimer="Aggregates real model metrics and clearly labeled simulated production/sensor data.",
    ),
]

DATASET_SUBDIRS = [
    "component_recognition",
    "assembly_verification",
    "defect_detection",
    "predictive_quality",
    "predictive_maintenance",
    "synthetic_sensor_data",
]


def _collect_hardware_snapshot() -> HardwareSnapshot:
    """Gather genuine host RAM, CPU, and disk metrics using psutil & stdlib."""
    settings = get_settings()
    vm = psutil.virtual_memory()
    disk = shutil.disk_usage(settings.project_root)
    gb = 1024**3

    return HardwareSnapshot(
        os_name=platform.system(),
        os_release=platform.release(),
        architecture=platform.machine(),
        python_version=sys.version.split()[0],
        cpu_cores_logical=os.cpu_count() or 1,
        ram_total_gb=round(vm.total / gb, 2),
        ram_available_gb=round(vm.available / gb, 2),
        ram_used_percent=round(vm.percent, 1),
        disk_total_gb=round(disk.total / gb, 2),
        disk_free_gb=round(disk.free / gb, 2),
        low_ram_mode=settings.low_ram_mode,
        max_image_size=settings.max_image_size,
    )


def _inspect_dataset_dirs() -> List[DatasetDirectoryStatus]:
    """Check presence and non-placeholder file counts for each dataset folder."""
    settings = get_settings()
    ignored_names = {".gitkeep", "README.md", ".DS_Store"}
    results: List[DatasetDirectoryStatus] = []

    for name in DATASET_SUBDIRS:
        folder = settings.datasets_dir / name
        exists = folder.is_dir()
        file_count = 0
        if exists:
            file_count = sum(
                1
                for entry in folder.rglob("*")
                if entry.is_file() and entry.name not in ignored_names
            )
        results.append(
            DatasetDirectoryStatus(
                name=name,
                path=f"datasets/{name}",
                exists=exists,
                file_count=file_count,
            )
        )
    return results


@router.get("/health", response_model=HealthResponse, summary="Service health check")
def health_check() -> HealthResponse:
    """Verify that the FastAPI backend is reachable and responsive."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        phase=settings.current_phase,
        environment=settings.environment,
        timestamp=datetime.now(timezone.utc),
    )


@router.get(
    "/system/status",
    response_model=SystemStatusResponse,
    summary="Live host & Phase 1 readiness status",
)
def system_status() -> SystemStatusResponse:
    """Return real host telemetry, module roadmap state, and dataset folder checks."""
    settings = get_settings()
    return SystemStatusResponse(
        service=settings.app_name,
        version=settings.app_version,
        current_phase=settings.current_phase,
        timestamp=datetime.now(timezone.utc),
        database_status=f"configured ({get_database_backend_name()})",
        ml_inference_status="not_loaded_phase_2_to_4",
        hardware=_collect_hardware_snapshot(),
        modules=MODULE_REGISTRY,
        datasets=_inspect_dataset_dirs(),
    )
