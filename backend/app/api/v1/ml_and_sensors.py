"""Phase 4 REST APIs for Module 4 (Quality), Module 5 (Maintenance), and Synthetic Sensors."""

from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path
import random
from typing import Any, Dict, List
import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.core.config import get_settings
from app.schemas.ml import (
    MaintenanceAlert,
    MaintenancePredictionRequest,
    MaintenancePredictionResponse,
    QualityPredictionRecord,
    QualityPredictionRequest,
    SensorReadingPayload,
    SensorReadingRecord,
)
from ml.training.registry import MLModelUnavailableError, ml_registry
from scripts.sensor_simulator import SIMULATED_MACHINES, generate_reading

predictions_router = APIRouter(prefix="/predictions", tags=["Predictive Quality (Module 4)"])
maintenance_router = APIRouter(prefix="/maintenance", tags=["Predictive Maintenance (Module 5)"])
sensors_router = APIRouter(prefix="/sensors", tags=["Simulated Sensor Data"])


def _log_path(folder: str, name: str) -> Path:
    path = get_settings().project_root / "backend" / "storage" / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _append_jsonl(path: Path, item: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(item) + "\n")


def _read_jsonl(path: Path, limit: int = 30) -> List[dict]:
    if not path.is_file():
        return []
    rows: List[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except Exception:
            continue
    rows.reverse()
    return rows[: max(1, min(limit, 200))]


# --- Module 4: Predictive Quality ---
@predictions_router.get("/quality/model-info", summary="Inspect SECOM predictive quality model status & metrics")
def quality_model_info() -> Dict[str, Any]:
    return ml_registry.get_quality_info()


@predictions_router.post(
    "/quality",
    response_model=QualityPredictionRecord,
    summary="Predict product quality failure risk using the trained SECOM benchmark model",
)
def predict_quality(payload: QualityPredictionRequest) -> QualityPredictionRecord:
    try:
        res = ml_registry.predict_quality(payload.sensor_values)
    except MLModelUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    record = QualityPredictionRecord(
        prediction_id=f"qpr_{uuid.uuid4().hex[:10]}",
        timestamp=datetime.now(timezone.utc),
        product_id=payload.product_id.strip(),
        **res,
    )
    _append_jsonl(_log_path("ml", "quality_history.jsonl"), record.model_dump(mode="json"))
    return record


@predictions_router.get("/quality/history", summary="List recent quality risk predictions")
def quality_history(limit: int = Query(25, ge=1, le=200)) -> Dict[str, Any]:
    items = _read_jsonl(_log_path("ml", "quality_history.jsonl"), limit=limit)
    return {"total": len(items), "results": items}


# --- Module 5: Predictive Maintenance ---
@maintenance_router.get("/model-info", summary="Inspect AI4I 2020 predictive maintenance model status & metrics")
def maintenance_model_info() -> Dict[str, Any]:
    return ml_registry.get_maintenance_info()


@maintenance_router.post(
    "/predict",
    response_model=MaintenancePredictionResponse,
    summary="Predict machine failure risk and auto-generate alerts above threshold",
)
def predict_maintenance(payload: MaintenancePredictionRequest) -> MaintenancePredictionResponse:
    try:
        res = ml_registry.predict_maintenance(
            machine_type=payload.machine_type,
            air_temperature_k=payload.air_temperature_k,
            process_temperature_k=payload.process_temperature_k,
            rotational_speed_rpm=payload.rotational_speed_rpm,
            torque_nm=payload.torque_nm,
            tool_wear_min=payload.tool_wear_min,
        )
    except MLModelUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc

    now = datetime.now(timezone.utc)
    alert_generated = False
    if res["health_status"] in ("Warning", "Critical"):
        alert = MaintenanceAlert(
            alert_id=f"alt_{uuid.uuid4().hex[:8]}",
            timestamp=now,
            machine_id=payload.machine_id,
            severity=res["health_status"],
            failure_risk_percent=res["failure_risk_percent"],
            message=(
                f"{payload.machine_id} predicted {res['health_status']} "
                f"({res['failure_risk_percent']:.1f}% failure risk; tool wear={payload.tool_wear_min} min, "
                f"torque={payload.torque_nm} Nm)."
            ),
            is_simulated=payload.is_simulated_input,
        )
        _append_jsonl(_log_path("ml", "maintenance_alerts.jsonl"), alert.model_dump(mode="json"))
        alert_generated = True

    record = MaintenancePredictionResponse(
        prediction_id=f"mnt_{uuid.uuid4().hex[:10]}",
        timestamp=now,
        machine_id=payload.machine_id,
        failure_probability=res["failure_probability"],
        failure_risk_percent=res["failure_risk_percent"],
        health_status=res["health_status"],
        model_used=res["model_used"],
        alert_generated=alert_generated,
        feature_importance=res["feature_importance"],
        is_simulated_input=payload.is_simulated_input,
    )
    _append_jsonl(_log_path("ml", "maintenance_history.jsonl"), record.model_dump(mode="json"))
    return record


@maintenance_router.get("/alerts", summary="List generated maintenance alerts")
def maintenance_alerts(limit: int = Query(30, ge=1, le=200)) -> Dict[str, Any]:
    items = _read_jsonl(_log_path("ml", "maintenance_alerts.jsonl"), limit=limit)
    return {"total": len(items), "alerts": items}


@maintenance_router.get("/machines", summary="List simulated machines and latest maintenance/sensor status")
def maintenance_machines() -> Dict[str, Any]:
    latest_sensors = _read_jsonl(_log_path("sensors", "readings.jsonl"), limit=50)
    latest_preds = _read_jsonl(_log_path("ml", "maintenance_history.jsonl"), limit=50)
    by_machine_sensor: Dict[str, dict] = {}
    for row in latest_sensors:
        by_machine_sensor.setdefault(row["machine_id"], row)
    by_machine_pred: Dict[str, dict] = {}
    for row in latest_preds:
        by_machine_pred.setdefault(row["machine_id"], row)

    machines = []
    for m in SIMULATED_MACHINES:
        mid = m["machine_id"]
        machines.append(
            {
                **m,
                "is_simulated": True,
                "latest_sensor": by_machine_sensor.get(mid),
                "latest_prediction": by_machine_pred.get(mid),
            }
        )
    return {"is_simulated_fleet": True, "machines": machines}


# --- Synthetic Sensor Simulator ---
@sensors_router.post(
    "/readings",
    response_model=SensorReadingRecord,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest a sensor reading (clearly flagged if simulated)",
)
def ingest_sensor_reading(payload: SensorReadingPayload) -> SensorReadingRecord:
    record = SensorReadingRecord(
        timestamp=datetime.now(timezone.utc).isoformat(),
        **payload.model_dump(),
    )
    _append_jsonl(_log_path("sensors", "readings.jsonl"), record.model_dump(mode="json"))
    return record


@sensors_router.get("/readings", summary="List recent simulated sensor readings")
def list_sensor_readings(limit: int = Query(30, ge=1, le=200)) -> Dict[str, Any]:
    items = _read_jsonl(_log_path("sensors", "readings.jsonl"), limit=limit)
    return {"is_simulated_warning": "Synthetic readings are simulated for demo/testing.", "total": len(items), "readings": items}


@sensors_router.get("/latest", summary="Get the latest reading per machine")
def latest_sensor_readings() -> Dict[str, Any]:
    items = _read_jsonl(_log_path("sensors", "readings.jsonl"), limit=100)
    latest: Dict[str, dict] = {}
    for row in items:
        latest.setdefault(row["machine_id"], row)
    return {"is_simulated": True, "latest": list(latest.values())}


@sensors_router.post("/simulate-tick", summary="Generate one clearly labeled simulated reading per machine")
def simulate_tick(stress: bool = Query(False, description="Force elevated wear/torque/temperature simulation")) -> Dict[str, Any]:
    rng = random.Random()
    generated = []
    for machine in SIMULATED_MACHINES:
        reading = asdict(generate_reading(machine, rng=rng, stress_mode=stress))
        _append_jsonl(_log_path("sensors", "readings.jsonl"), reading)
        generated.append(reading)
    return {
        "is_simulated": True,
        "data_source": "synthetic_sensor_simulator",
        "generated_count": len(generated),
        "readings": generated,
    }
