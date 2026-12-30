"""Phase 3 tests for Module 2 (Intelligent Assembly Verification)."""

from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.assembly_engine import evaluate_assembly

client = TestClient(app)


def test_evaluate_assembly_pass() -> None:
    verdict, missing, excess, unexpected, score = evaluate_assembly(
        {"bolt": 4, "nut": 4},
        {"bolt": 4, "nut": 4},
    )
    assert verdict == "PASS"
    assert missing == []
    assert excess == []
    assert unexpected == []
    assert score == 100.0


def test_evaluate_assembly_missing_excess_unexpected() -> None:
    verdict, missing, excess, unexpected, score = evaluate_assembly(
        {"bolt": 4, "nut": 2},
        {"bolt": 2, "nut": 3, "screw": 1},
        allow_unexpected=False,
    )
    assert verdict == "FAIL"
    assert [(m.label, m.difference) for m in missing] == [("bolt", -2)]
    assert [(e.label, e.difference) for e in excess] == [("nut", 1)]
    assert [(u.label, u.detected) for u in unexpected] == [("screw", 1)]
    assert 0.0 <= score < 100.0


def test_assembly_verify_endpoint_inline_rule() -> None:
    with patch("app.api.v1.assembly.append_history") as mock_append:
        response = client.post(
            "/api/assembly/verify",
            json={
                "product_id": "ASM-UNIT-001",
                "expected_components": {"bolt": 4, "nut": 4},
                "detected_counts": {"bolt": 3, "nut": 4, "washer": 1},
                "allow_unexpected": False,
            },
        )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "FAIL"
    assert body["product_id"] == "ASM-UNIT-001"
    assert len(body["missing_components"]) == 1
    assert len(body["unexpected_components"]) == 1
    assert "FAILED" in body["report_summary"]
    mock_append.assert_called_once()


def test_assembly_configs_list() -> None:
    response = client.get("/api/assembly/configs")
    assert response.status_code == 200
    configs = response.json()
    assert len(configs) >= 2
    assert any("cfg_wheel_hub_v1" == c["config_id"] for c in configs)
