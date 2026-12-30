"""Phase 3 tests for Module 3 (Visual Defect Detection)."""

from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from ml.defect_detection.inspector import DefectFinding, DefectInspectionResult

client = TestClient(app)


def _sample_jpeg_bytes() -> bytes:
    img = Image.new("RGB", (64, 64), color=(120, 120, 120))
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_defect_model_info_endpoint() -> None:
    response = client.get("/api/defects/model-info")
    assert response.status_code == 200
    body = response.json()
    assert body["readiness"] in ("custom_yolo_ready", "anomaly_baseline_ready", "not_trained")
    assert "general industrial" in body["dataset_note"].lower()


def test_defect_rejects_bad_file_type() -> None:
    response = client.post(
        "/api/defects/detect",
        files={"file": ("report.pdf", b"%PDF", "application/pdf")},
    )
    assert response.status_code == 400


def test_defect_untrained_returns_503() -> None:
    with patch("app.api.v1.defects.defect_inspector.get_model_status", return_value={"active_mode": "none", "note": "Not trained"}):
        response = client.post(
            "/api/defects/detect",
            files={"file": ("part.jpg", _sample_jpeg_bytes(), "image/jpeg")},
        )
    assert response.status_code == 503


def test_defect_detect_contract_with_stubbed_result(tmp_path: Path) -> None:
    stub = DefectInspectionResult(
        inspection_id="deadbeef1234",
        model_mode="anomaly_baseline",
        model_name="reference_baseline (MVTec AD / metal_nut)",
        dataset_label="MVTec AD / metal_nut",
        classification="defective",
        severity="medium",
        anomaly_score=3.85,
        threshold=2.5,
        supported_classes=["normal", "surface_anomaly"],
        findings=[DefectFinding(label="surface_anomaly", confidence=0.77)],
        inference_time_ms=8.4,
        overlay_image_path=tmp_path / "deadbeef1234.jpg",
        disclaimer="Unsupervised anomaly baseline only.",
    )
    with (
        patch("app.api.v1.defects.defect_inspector.inspect", return_value=stub),
        patch("app.api.v1.defects._append_defect_history") as mock_append,
    ):
        response = client.post(
            "/api/defects/detect",
            files={"file": ("sample.jpg", _sample_jpeg_bytes(), "image/jpeg")},
        )
    assert response.status_code == 200
    body = response.json()
    assert body["classification"] == "defective"
    assert body["severity"] == "medium"
    assert body["overlay_image_url"] == "/api/defects/images/deadbeef1234.jpg"
    mock_append.assert_called_once()


def test_defect_blocks_path_traversal() -> None:
    response = client.get("/api/defects/images/..%2F..%2Fetc%2Fpasswd")
    assert response.status_code in (400, 404)
