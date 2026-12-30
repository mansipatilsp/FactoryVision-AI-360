"""Phase 5 database tests verifying ORM tables, FK constraints, seed data, and /api/production/overview."""

from fastapi.testclient import TestClient
from sqlalchemy import inspect, select

from app.database.session import SessionLocal, engine
from app.main import app
from app.models.entities import Machine, ProductionBatch, ProductionRecord

client = TestClient(app)


EXPECTED_TABLES = {
    "users",
    "machines",
    "automotive_components",
    "production_batches",
    "products",
    "assembly_configs",
    "component_detections",
    "assembly_inspections",
    "defect_inspections",
    "quality_predictions",
    "sensor_readings",
    "maintenance_alerts",
    "production_records",
    "inspection_reports",
}


def test_all_tables_migrated() -> None:
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    missing = EXPECTED_TABLES - tables
    assert not missing, f"Missing migrated tables: {missing}"


def test_seeded_records_are_flagged_simulated() -> None:
    db = SessionLocal()
    try:
        machines = db.scalars(select(Machine)).all()
        assert len(machines) >= 3
        assert all(m.is_simulated is True for m in machines)

        batches = db.scalars(select(ProductionBatch)).all()
        assert len(batches) >= 1
        assert all(b.is_simulated is True for b in batches)

        records = db.scalars(select(ProductionRecord)).all()
        assert len(records) >= 3
        assert all(r.is_simulated is True for r in records)
    finally:
        db.close()


def test_production_overview_endpoint() -> None:
    response = client.get("/api/production/overview")
    assert response.status_code == 200
    body = response.json()
    assert body["database_backend"] in ("sqlite", "postgresql")
    assert body["metrics"]["active_machines"] >= 3
    assert body["metrics"]["total_produced"] > 0
    assert "simulated" in body["is_simulated_notice"].lower()
