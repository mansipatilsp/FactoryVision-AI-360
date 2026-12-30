"""Phase 4 tests for Modules 4 & 5 (Quality, Maintenance) and Synthetic Sensors."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from scripts.sensor_simulator import SIMULATED_MACHINES, generate_reading

client = TestClient(app)


def test_sensor_simulator_labels_simulated() -> None:
    reading = generate_reading(SIMULATED_MACHINES[0], stress_mode=False)
    assert reading.is_simulated is True
    assert reading.data_source == "synthetic_sensor_simulator"
    assert reading.air_temperature_k > 250


def test_simulate_tick_endpoint() -> None:
    with patch("app.api.v1.ml_and_sensors._append_jsonl"):
        response = client.post("/api/sensors/simulate-tick?stress=false")
    assert response.status_code == 200
    body = response.json()
    assert body["is_simulated"] is True
    assert body["generated_count"] == len(SIMULATED_MACHINES)
    assert all(r["is_simulated"] is True for r in body["readings"])


def test_maintenance_model_info_contract() -> None:
    response = client.get("/api/maintenance/model-info")
    assert response.status_code == 200
    body = response.json()
    assert "ready" in body
    assert "AI4I 2020" in body["dataset"]


def test_quality_model_info_disclaimer() -> None:
    response = client.get("/api/predictions/quality/model-info")
    assert response.status_code == 200
    body = response.json()
    assert "ready" in body
    assert "semiconductor" in body["dataset_note"].lower()


def test_maintenance_predict_generates_alert_on_critical() -> None:
    stub = {
        "failure_probability": 0.84,
        "failure_risk_percent": 84.0,
        "health_status": "Critical",
        "model_used": "XGBoost",
        "feature_importance": [{"feature": "Torque [Nm]", "importance": 0.42}],
    }
    with (
        patch("app.api.v1.ml_and_sensors.ml_registry.predict_maintenance", return_value=stub),
        patch("app.api.v1.ml_and_sensors._append_jsonl") as mock_log,
    ):
        response = client.post(
            "/api/maintenance/predict",
            json={
                "machine_id": "MCH-CNC-01",
                "machine_type": "M",
                "air_temperature_k": 304.0,
                "process_temperature_k": 315.5,
                "rotational_speed_rpm": 1280,
                "torque_nm": 68.0,
                "tool_wear_min": 230,
                "is_simulated_input": True,
            },
        )
    assert response.status_code == 200
    body = response.json()
    assert body["health_status"] == "Critical"
    assert body["alert_generated"] is True
    assert mock_log.call_count == 2  # alert + history


def test_quality_predict_contract() -> None:
    stub = {
        "quality_fail_probability": 0.22,
        "quality_risk_percent": 22.0,
        "predicted_outcome": "PASS_LIKELY",
        "risk_category": "Low Risk",
        "model_used": "Random Forest",
        "provided_sensors": 2,
        "total_model_sensors": 40,
        "feature_importance": [{"feature": "sensor_59", "importance": 0.12}],
        "dataset_note": "SECOM semiconductor benchmark.",
    }
    with (
        patch("app.api.v1.ml_and_sensors.ml_registry.predict_quality", return_value=stub),
        patch("app.api.v1.ml_and_sensors._append_jsonl"),
    ):
        response = client.post(
            "/api/predictions/quality",
            json={"product_id": "P-100", "sensor_values": {"sensor_59": 1.2, "sensor_103": -0.3}},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["predicted_outcome"] == "PASS_LIKELY"
    assert body["risk_category"] == "Low Risk"
