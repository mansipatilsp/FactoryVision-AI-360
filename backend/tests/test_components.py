"""Phase 2 tests for Module 1 (AI Component Recognition) API and helpers."""

from io import BytesIO
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app
from ml.component_recognition.detector import (
    DetectionBox,
    InferenceResult,
    compute_missing_components,
)

client = TestClient(app)


def _sample_jpeg_bytes() -> bytes:
    img = Image.new("RGB", (64, 64), color=(20, 40, 80))
    buf = BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_model_info_endpoint() -> None:
    response = client.get("/api/components/model-info")
    assert response.status_code == 200
    body = response.json()
    assert "ultralytics_installed" in body
    assert "custom_weights_present" in body
    assert body["custom_weights_path"] == "models/component_detection/best.pt"


def test_reject_unsupported_file_type() -> None:
    response = client.post(
        "/api/components/detect",
        files={"file": ("notes.txt", b"not an image", "text/plain")},
    )
    assert response.status_code == 400
    assert "Unsupported image format" in response.json()["detail"]


def test_reject_invalid_expected_counts_json() -> None:
    response = client.post(
        "/api/components/detect",
        files={"file": ("part.jpg", _sample_jpeg_bytes(), "image/jpeg")},
        data={"expected_counts_json": "{not-valid-json}"},
    )
    assert response.status_code == 400
    assert "valid JSON" in response.json()["detail"]


def test_block_path_traversal_on_images_endpoint() -> None:
    response = client.get("/api/components/images/..%2F..%2Fetc%2Fpasswd")
    assert response.status_code in (400, 404)


def test_compute_missing_components() -> None:
    missing = compute_missing_components({"bolt": 2, "nut": 4}, {"bolt": 4, "nut": 4, "washer": 1})
    assert missing == [
        {"label": "bolt", "expected": 4, "detected": 2, "missing": 2},
        {"label": "washer", "expected": 1, "detected": 0, "missing": 1},
    ]


def test_detect_pipeline_contract_with_stubbed_inference(tmp_path: Path) -> None:
    fake_result = InferenceResult(
        detection_id="a1b2c3d4e5f6",
        model_name="stub-test-model",
        is_custom_automotive_model=True,
        image_width=64,
        image_height=64,
        inference_time_ms=12.5,
        detections=[DetectionBox(0, "bolt", 0.91, [10.0, 12.0, 30.0, 32.0])],
        counts={"bolt": 1},
        annotated_image_path=tmp_path / "a1b2c3d4e5f6.jpg",
    )

    with (
        patch("app.api.v1.components.detector_service.predict", return_value=fake_result),
        patch("app.api.v1.components.append_detection") as mock_append,
    ):
        response = client.post(
            "/api/components/detect",
            files={"file": ("part.jpg", _sample_jpeg_bytes(), "image/jpeg")},
            data={
                "source": "upload",
                "confidence": "0.35",
                "expected_counts_json": '{"bolt": 2, "nut": 1}',
            },
        )

    assert response.status_code == 200
    body = response.json()
    assert body["detection_id"] == "a1b2c3d4e5f6"
    assert body["total_detected"] == 1
    assert body["counts"] == {"bolt": 1}
    assert body["missing_components"] == [
        {"label": "bolt", "expected": 2, "detected": 1, "missing": 1},
        {"label": "nut", "expected": 1, "detected": 0, "missing": 1},
    ]
    assert body["annotated_image_url"] == "/api/components/images/a1b2c3d4e5f6.jpg"
    mock_append.assert_called_once()
