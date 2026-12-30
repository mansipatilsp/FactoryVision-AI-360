"""Module 1: AI Component Recognition REST API endpoints."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Dict, Literal, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse

from app.core.config import get_settings
from app.schemas.components import (
    ComponentDetectionResponse,
    ComponentHistoryResponse,
    ComponentModelInfoResponse,
    DetectionItem,
    MissingComponentItem,
)
from app.services.detection_history import append_detection, list_detections
from ml.component_recognition.detector import (
    ModelUnavailableError,
    compute_missing_components,
    detector_service,
)

router = APIRouter(prefix="/components", tags=["Component Recognition (Module 1)"])

ALLOWED_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB limit
SAFE_IMAGE_FILENAME = re.compile(r"^[a-f0-9]{12}\.jpg$")


def _parse_expected_counts(raw_json: Optional[str]) -> Optional[Dict[str, int]]:
    if not raw_json or not raw_json.strip():
        return None
    try:
        parsed = json.loads(raw_json)
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"expected_counts_json must be valid JSON: {exc.msg}",
        ) from exc

    if not isinstance(parsed, dict):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="expected_counts_json must be a JSON object mapping class name to integer count.",
        )

    cleaned: Dict[str, int] = {}
    for k, v in parsed.items():
        if not isinstance(k, str) or not k.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Component names in expected_counts_json must be non-empty strings.",
            )
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Expected count for '{k}' must be a non-negative integer.",
            )
        cleaned[k.strip()] = v
    return cleaned


@router.get(
    "/model-info",
    response_model=ComponentModelInfoResponse,
    summary="Inspect YOLO model readiness without loading weights into RAM",
)
def get_model_info() -> ComponentModelInfoResponse:
    return ComponentModelInfoResponse(**detector_service.get_model_status())


@router.post(
    "/detect",
    response_model=ComponentDetectionResponse,
    summary="Run automotive component detection on an uploaded image or webcam frame",
)
async def detect_components(
    file: UploadFile = File(..., description="Image file (JPEG, PNG, or WEBP)"),
    source: Literal["upload", "webcam"] = Form("upload"),
    confidence: float = Form(0.25, ge=0.05, le=0.95),
    expected_counts_json: Optional[str] = Form(None),
    allow_coco_fallback: bool = Form(True),
) -> ComponentDetectionResponse:
    filename = file.filename or "frame.jpg"
    ext = Path(filename).suffix.lower()
    content_type = (file.content_type or "").lower()

    if content_type not in ALLOWED_MIME_TYPES and ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Upload JPEG, PNG, or WEBP.",
        )

    expected_counts = _parse_expected_counts(expected_counts_json)
    payload = await file.read()

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="Image exceeds the 10 MB upload limit.",
        )

    try:
        result = detector_service.predict(
            image_bytes=payload,
            confidence_threshold=confidence,
            save_annotated=True,
            allow_coco_fallback=allow_coco_fallback,
        )
    except ModelUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to decode or process image: {exc}",
        ) from exc

    missing = compute_missing_components(result.counts, expected_counts)
    annotated_url = (
        f"/api/components/images/{result.annotated_image_path.name}"
        if result.annotated_image_path
        else None
    )

    warning: Optional[str] = None
    if not result.is_custom_automotive_model:
        warning = (
            "Running pretrained COCO fallback weights (not trained on nuts, bolts, screws, or gears). "
            "Train your custom dataset and save weights to models/component_detection/best.pt."
        )

    response = ComponentDetectionResponse(
        detection_id=result.detection_id,
        timestamp=datetime.now(timezone.utc),
        source=source,
        filename=Path(filename).name,
        model_name=result.model_name,
        is_custom_automotive_model=result.is_custom_automotive_model,
        confidence_threshold=confidence,
        image_width=result.image_width,
        image_height=result.image_height,
        inference_time_ms=result.inference_time_ms,
        total_detected=len(result.detections),
        detections=[
            DetectionItem(
                class_id=b.class_id,
                label=b.label,
                confidence=b.confidence,
                bbox_xyxy=b.bbox_xyxy,
            )
            for b in result.detections
        ],
        counts=result.counts,
        expected_counts=expected_counts,
        missing_components=[MissingComponentItem(**item) for item in missing],
        annotated_image_url=annotated_url,
        warning=warning,
    )
    append_detection(response)
    return response


@router.get(
    "/results",
    response_model=ComponentHistoryResponse,
    summary="List recent component detection results",
)
def get_detection_results(limit: int = Query(25, ge=1, le=200)) -> ComponentHistoryResponse:
    items = list_detections(limit=limit)
    return ComponentHistoryResponse(total=len(items), results=items)


@router.get(
    "/images/{filename}",
    summary="Serve a saved annotated detection image",
    include_in_schema=True,
)
def get_annotated_image(filename: str) -> FileResponse:
    if not SAFE_IMAGE_FILENAME.match(filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid annotated image identifier.",
        )
    image_path = get_settings().project_root / "backend" / "storage" / "detections" / filename
    if not image_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Annotated image not found.")
    return FileResponse(image_path, media_type="image/jpeg")
