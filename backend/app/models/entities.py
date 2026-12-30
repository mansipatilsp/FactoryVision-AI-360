"""SQLAlchemy 2.x ORM models for FactoryVision AI 360.

Covers all required manufacturing entities (Section 8):
Users, Machines, Automotive Components, Production Batches, Products,
Assembly Configs, Component Detections, Assembly Inspections, Defect Inspections,
Quality Predictions, Sensor Readings, Maintenance Alerts, Production Records,
and Inspection Reports.

Note: Images are stored on disk/object storage with string path references only —
never stored as large binary blobs inside database rows.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(32), default="engineer", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class Machine(Base):
    __tablename__ = "machines"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    machine_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    machine_type: Mapped[str] = mapped_column(String(4), default="M", nullable=False)  # L, M, H
    line_name: Mapped[str] = mapped_column(String(100), default="Line A", nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Healthy", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    operating_hours: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    sensor_readings: Mapped[List["SensorReading"]] = relationship(back_populates="machine")
    alerts: Mapped[List["MaintenanceAlert"]] = relationship(back_populates="machine")
    production_records: Mapped[List["ProductionRecord"]] = relationship(back_populates="machine")


class AutomotiveComponent(Base):
    __tablename__ = "automotive_components"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ProductionBatch(Base):
    __tablename__ = "production_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    batch_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    product_name: Mapped[str] = mapped_column(String(150), nullable=False)
    target_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    defect_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="active", nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    products: Mapped[List["Product"]] = relationship(back_populates="batch")
    production_records: Mapped[List["ProductionRecord"]] = relationship(back_populates="batch")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    product_identifier: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("production_batches.id", ondelete="SET NULL"), nullable=True)
    model_name: Mapped[str] = mapped_column(String(150), default="Automotive Sub-Assembly", nullable=False)
    overall_status: Mapped[str] = mapped_column(String(32), default="PENDING", index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    batch: Mapped[Optional["ProductionBatch"]] = relationship(back_populates="products")


class AssemblyConfigRecord(Base):
    __tablename__ = "assembly_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    config_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    expected_components: Mapped[Dict[str, int]] = mapped_column(JSON, nullable=False)
    allow_unexpected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


class ComponentDetection(Base):
    __tablename__ = "component_detections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    detection_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)  # upload | webcam
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)
    is_custom_automotive_model: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    confidence_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    total_detected: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    counts_json: Mapped[Dict[str, int]] = mapped_column(JSON, default=dict, nullable=False)
    detections_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    missing_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    annotated_image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    inference_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True, nullable=False)


class AssemblyInspection(Base):
    __tablename__ = "assembly_inspections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inspection_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    product_identifier: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    config_name: Mapped[str] = mapped_column(String(150), nullable=False)
    status: Mapped[str] = mapped_column(String(16), index=True, nullable=False)  # PASS | FAIL
    expected_json: Mapped[Dict[str, int]] = mapped_column(JSON, default=dict, nullable=False)
    detected_json: Mapped[Dict[str, int]] = mapped_column(JSON, default=dict, nullable=False)
    missing_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    excess_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    unexpected_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    compliance_score_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    report_summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    inspector_notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True, nullable=False)


class DefectInspection(Base):
    __tablename__ = "defect_inspections"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    inspection_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    source: Mapped[str] = mapped_column(String(32), nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    model_mode: Mapped[str] = mapped_column(String(64), nullable=False)
    model_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dataset_label: Mapped[str] = mapped_column(String(150), nullable=False)
    classification: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # normal | defective
    severity: Mapped[str] = mapped_column(String(32), default="none", nullable=False)
    anomaly_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    threshold: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    findings_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, default=list, nullable=False)
    overlay_image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    inference_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    disclaimer: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True, nullable=False)


class QualityPrediction(Base):
    __tablename__ = "quality_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    prediction_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    product_identifier: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    quality_fail_probability: Mapped[float] = mapped_column(Float, nullable=False)
    quality_risk_percent: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_outcome: Mapped[str] = mapped_column(String(32), nullable=False)
    risk_category: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    model_used: Mapped[str] = mapped_column(String(120), nullable=False)
    provided_sensors: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_model_sensors: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    dataset_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True, nullable=False)


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    machine_id: Mapped[Optional[int]] = mapped_column(ForeignKey("machines.id", ondelete="SET NULL"), nullable=True)
    machine_code: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    machine_name: Mapped[str] = mapped_column(String(150), nullable=False)
    machine_type: Mapped[str] = mapped_column(String(4), default="M", nullable=False)
    air_temperature_k: Mapped[float] = mapped_column(Float, nullable=False)
    process_temperature_k: Mapped[float] = mapped_column(Float, nullable=False)
    rotational_speed_rpm: Mapped[int] = mapped_column(Integer, nullable=False)
    torque_nm: Mapped[float] = mapped_column(Float, nullable=False)
    tool_wear_min: Mapped[int] = mapped_column(Integer, nullable=False)
    vibration_mm_s: Mapped[float] = mapped_column(Float, nullable=False)
    machine_load_pct: Mapped[float] = mapped_column(Float, nullable=False)
    pressure_bar: Mapped[float] = mapped_column(Float, nullable=False)
    operating_hours: Mapped[float] = mapped_column(Float, nullable=False)
    production_speed_upm: Mapped[float] = mapped_column(Float, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    data_source: Mapped[str] = mapped_column(String(64), default="synthetic_sensor_simulator", nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True, nullable=False)

    machine: Mapped[Optional["Machine"]] = relationship(back_populates="sensor_readings")


class MaintenanceAlert(Base):
    __tablename__ = "maintenance_alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    alert_id: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    machine_id: Mapped[Optional[int]] = mapped_column(ForeignKey("machines.id", ondelete="SET NULL"), nullable=True)
    machine_code: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    severity: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # Warning | Critical
    failure_risk_percent: Mapped[float] = mapped_column(Float, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True, nullable=False)

    machine: Mapped[Optional["Machine"]] = relationship(back_populates="alerts")


class ProductionRecord(Base):
    __tablename__ = "production_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    batch_id: Mapped[Optional[int]] = mapped_column(ForeignKey("production_batches.id", ondelete="SET NULL"), nullable=True)
    machine_id: Mapped[Optional[int]] = mapped_column(ForeignKey("machines.id", ondelete="SET NULL"), nullable=True)
    record_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    units_produced: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    units_inspected: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    units_defective: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    downtime_minutes: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_simulated: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    batch: Mapped[Optional["ProductionBatch"]] = relationship(back_populates="production_records")
    machine: Mapped[Optional["Machine"]] = relationship(back_populates="production_records")


class InspectionReport(Base):
    __tablename__ = "inspection_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    report_code: Mapped[str] = mapped_column(String(64), unique=True, index=True, nullable=False)
    product_identifier: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    product_id: Mapped[Optional[int]] = mapped_column(ForeignKey("products.id", ondelete="SET NULL"), nullable=True)
    component_detection_id: Mapped[Optional[int]] = mapped_column(ForeignKey("component_detections.id", ondelete="SET NULL"), nullable=True)
    assembly_inspection_id: Mapped[Optional[int]] = mapped_column(ForeignKey("assembly_inspections.id", ondelete="SET NULL"), nullable=True)
    defect_inspection_id: Mapped[Optional[int]] = mapped_column(ForeignKey("defect_inspections.id", ondelete="SET NULL"), nullable=True)
    final_status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)  # PASS | FAIL | REVIEW
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, index=True, nullable=False)
