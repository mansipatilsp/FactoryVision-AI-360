"""Phase 6 tests for Production Analytics, Real Model Performance Dashboard, and Reports."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_production_analytics_endpoint() -> None:
    response = client.get("/api/production/analytics")
    assert response.status_code == 200
    body = response.json()
    assert body["is_simulated"] is True
    assert len(body["daily_trends"]) >= 3
    assert len(body["machine_breakdown"]) >= 3
    assert len(body["batches"]) >= 1
    assert isinstance(body["insights"], list)


def test_model_performance_endpoint_reads_real_reports() -> None:
    response = client.get("/api/production/models")
    assert response.status_code == 200
    body = response.json()
    # We evaluated 6 real public benchmarks: AI4I, SECOM, KSDD, KSDD2, Steel Plates, Hydraulic
    assert body["evaluated_count"] >= 6
    datasets = " ".join(m["dataset"] for m in body["models"])
    assert "AI4I 2020" in datasets
    assert "SECOM" in datasets
    assert "KolektorSDD2" in datasets
    assert "Steel Plates" in datasets
    assert "Hydraulic" in datasets


def test_export_report_endpoint() -> None:
    response = client.get("/api/production/reports")
    assert response.status_code == 200
    body = response.json()
    assert "overview" in body
    assert "analytics" in body
    assert "model_benchmarks" in body
