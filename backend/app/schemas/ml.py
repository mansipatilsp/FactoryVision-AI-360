"""Pydantic schemas for Module 4 (Predictive Quality), Module 5 (Maintenance), and Sensor Simulator."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field


# --- Module 4: Predictive Quality ---
class QualityPredictionRequest(BaseModel):
    product_id: str = Field(default="PROD-Q-001", min_length=1, max_length=64)
    sensor_values: Dict[str, Optional[float]] = Field(
        default_factory=dict,
        description="Optional map of SECOM sensor IDs (e.g. sensor_59) to numeric measurements.",
    )


class QualityPredictionRecord(BaseModel):
    prediction_id: str
    timestamp: datetime
    product_id: str
    quality_fail_probability: float = Field(ge=0.0, le=1.0)
    quality_risk_percent: float = Field(ge=0.0, le=100.0)
    predicted_outcome: Literal["PASS_LIKELY", "FAIL_RISK"]
    risk_category: Literal["Low Risk", "Medium Risk", "High Risk"]
    model_used: str
    provided_sensors: int
    total_model_sensors: int
    feature_importance: List[Dict[str, Any]]
    dataset_note: str


# --- Module 5: Predictive Maintenance ---
class MaintenancePredictionRequest(BaseModel):
    machine_id: str = Field(default="MCH-CNC-01", min_length=1, max_length=64)
    machine_type: Literal["L", "M", "H"] = "M"
    air_temperature_k: float = Field(default=300.0, ge=250.0, le=350.0)
    process_temperature_k: float = Field(default=310.0, ge=260.0, le=370.0)
    rotational_speed_rpm: int = Field(default=1500, ge=500, le=4000)
    torque_nm: float = Field(default=40.0, ge=0.0, le=150.0)
    tool_wear_min: int = Field(default=80, ge=0, le=400)
    vibration_mm_s: Optional[float] = Field(default=None, ge=0.0, le=50.0)
    machine_load_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    operating_hours: Optional[float] = Field(default=None, ge=0.0)
    is_simulated_input: bool = False


class MaintenancePredictionResponse(BaseModel):
    prediction_id: str
    timestamp: datetime
    machine_id: str
    failure_probability: float = Field(ge=0.0, le=1.0)
    failure_risk_percent: float = Field(ge=0.0, le=100.0)
    health_status: Literal["Healthy", "Warning", "Critical"]
    model_used: str
    alert_generated: bool
    feature_importance: List[Dict[str, Any]]
    is_simulated_input: bool


class MaintenanceAlert(BaseModel):
    alert_id: str
    timestamp: datetime
    machine_id: str
    severity: Literal["Warning", "Critical"]
    failure_risk_percent: float
    message: str
    is_simulated: bool


# --- Synthetic Sensor Simulator ---
class SensorReadingPayload(BaseModel):
    machine_id: str
    machine_name: str = "Simulated Machine"
    machine_type: Literal["L", "M", "H"] = "M"
    air_temperature_k: float
    process_temperature_k: float
    rotational_speed_rpm: int
    torque_nm: float
    tool_wear_min: int
    vibration_mm_s: float
    machine_load_pct: float
    pressure_bar: float
    operating_hours: float
    production_speed_upm: float
    is_simulated: bool = True
    data_source: str = "synthetic_sensor_simulator"


class SensorReadingRecord(SensorReadingPayload):
    timestamp: str
