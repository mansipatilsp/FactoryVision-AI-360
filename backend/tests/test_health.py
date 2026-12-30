"""Phase 1 automated tests for FactoryVision AI 360 backend."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_root_metadata() -> None:
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["service"] == "FactoryVision AI 360"
    assert body["phase"] == 7
    assert body["health"] == "/api/health"


def test_health_endpoint() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["phase"] == 7
    assert "timestamp" in body


def test_system_status_endpoint() -> None:
    response = client.get("/api/system/status")
    assert response.status_code == 200
    body = response.json()

    assert body["current_phase"] == 7
    assert body["database_status"].startswith("configured (")
    assert body["ml_inference_status"] == "not_loaded_phase_2_to_4"

    # Real host telemetry sanity checks
    hardware = body["hardware"]
    assert hardware["ram_total_gb"] > 0
    assert hardware["disk_total_gb"] > 0
    assert hardware["cpu_cores_logical"] >= 1

    # All 6 core AI modules active in Phase 6
    assert len(body["modules"]) == 6
    assert all(mod["status"] == "active" for mod in body["modules"])
    assert len(body["datasets"]) == 6
    assert all(ds["exists"] is True for ds in body["datasets"])
