"""Pydantic response schemas for health and system status endpoints."""

from datetime import datetime
from typing import List, Literal

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Lightweight liveness/readiness check payload."""

    status: Literal["ok"] = "ok"
    service: str
    version: str
    phase: int
    environment: str
    timestamp: datetime


class HardwareSnapshot(BaseModel):
    """Live runtime host telemetry read from OS (no fabricated values)."""

    os_name: str
    os_release: str
    architecture: str
    python_version: str
    cpu_cores_logical: int
    ram_total_gb: float = Field(ge=0)
    ram_available_gb: float = Field(ge=0)
    ram_used_percent: float = Field(ge=0, le=100)
    disk_total_gb: float = Field(ge=0)
    disk_free_gb: float = Field(ge=0)
    low_ram_mode: bool
    max_image_size: int


class ModuleReadiness(BaseModel):
    """Implementation status of each of the six core AI modules."""

    id: int
    key: str
    name: str
    target_phase: int
    status: Literal["active", "planned"]
    dataset_dir: str
    primary_data_sources: str
    data_disclaimer: str


class DatasetDirectoryStatus(BaseModel):
    """Presence and file-count summary of a centralized dataset directory."""

    name: str
    path: str
    exists: bool
    file_count: int = Field(
        ge=0,
        description="Number of data files excluding .gitkeep and README.md",
    )


class SystemStatusResponse(BaseModel):
    """Comprehensive Phase 1 system verification payload."""

    service: str
    version: str
    current_phase: int
    timestamp: datetime
    database_status: str
    ml_inference_status: Literal["not_loaded_phase_2_to_4"]
    hardware: HardwareSnapshot
    modules: List[ModuleReadiness]
    datasets: List[DatasetDirectoryStatus]
