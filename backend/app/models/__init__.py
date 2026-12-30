"""Export ORM models so Alembic autogenerate detects every table."""

from app.models.entities import (
    AssemblyConfigRecord,
    AssemblyInspection,
    AutomotiveComponent,
    ComponentDetection,
    DefectInspection,
    InspectionReport,
    Machine,
    MaintenanceAlert,
    Product,
    ProductionBatch,
    ProductionRecord,
    QualityPrediction,
    SensorReading,
    User,
)

__all__ = [
    "AssemblyConfigRecord",
    "AssemblyInspection",
    "AutomotiveComponent",
    "ComponentDetection",
    "DefectInspection",
    "InspectionReport",
    "Machine",
    "MaintenanceAlert",
    "Product",
    "ProductionBatch",
    "ProductionRecord",
    "QualityPrediction",
    "SensorReading",
    "User",
]
