"""Module 3: Visual Defect Detection REST API endpoints."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import List, Literal

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse

from app.core.config import get_settings
from app.schemas.defects import (
    DefectFindingItem,
    DefectHistoryResponse,
    DefectInspectionRecord,
    DefectModelInfoResponse,
)
from ml.defect_detection.inspector import DefectModelUnavailableError, defect_inspector

router = APIRouter(prefix="/defects", tags=["Defect Detection (Module 3)"])

ALLOWED_MIME_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
SAFE_IMAGE_FILENAME = re.compile(r"^[a-f0-9]{12}\.jpg$")


def _history_file() -> Path:
    path = get_settings().project_root / "backend" / "storage" / "defects" / "history.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _append_defect_history(record: DefectInspectionRecord) -> None:
    with _history_file().open("a", encoding="utf-8") as f:
        f.write(record.model_dump_json() + "\n")


def _list_defect_history(limit: int = 25) -> List[DefectInspectionRecord]:
    path = _history_file()
    if not path.is_file():
        return []
    items: List[DefectInspectionRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw:
            continue
        try:
            items.append(DefectInspectionRecord.model_validate(json.loads(raw)))
        except Exception:
            continue
    items.reverse()
    return items[: max(1, min(limit, 200))]


@router.get("/model-info", response_model=DefectModelInfoResponse, summary="Inspect defect model readiness")
def get_defect_model_info() -> DefectModelInfoResponse:
    return DefectModelInfoResponse(**defect_inspector.get_model_status())


@router.post(
    "/detect",
    response_model=DefectInspectionRecord,
    summary="Inspect an uploaded or webcam image for surface defects/anomalies",
)
async def detect_defects(
    file: UploadFile = File(...),
    source: Literal["upload", "webcam"] = Form("upload"),
    confidence: float = Form(0.25, ge=0.05, le=0.95),
) -> DefectInspectionRecord:
    filename = file.filename or "defect_frame.jpg"
    ext = Path(filename).suffix.lower()
    content_type = (file.content_type or "").lower()

    if content_type not in ALLOWED_MIME_TYPES and ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Upload JPEG, PNG, or WEBP.",
        )

    payload = await file.read()
    if not payload:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Uploaded image is empty.")
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Image exceeds 10 MB limit.")

    try:
        res = defect_inspector.inspect(payload, confidence_threshold=confidence)
    except DefectModelUnavailableError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Failed to inspect image: {exc}") from exc

    overlay_url = (
        f"/api/defects/images/{res.overlay_image_path.name}" if res.overlay_image_path else None
    )
    record = DefectInspectionRecord(
        inspection_id=res.inspection_id,
        timestamp=datetime.now(timezone.utc),
        source=source,
        filename=Path(filename).name,
        model_mode=res.model_mode,
        model_name=res.model_name,
        dataset_label=res.dataset_label,
        classification=res.classification,
        severity=res.severity,
        anomaly_score=res.anomaly_score,
        threshold=res.threshold,
        supported_classes=res.supported_classes,
        findings=[
            DefectFindingItem(label=f.label, confidence=f.confidence, bbox_xyxy=f.bbox_xyxy)
            for f in res.findings
        ],
        inference_time_ms=res.inference_time_ms,
        overlay_image_url=overlay_url,
        disclaimer=res.disclaimer,
    )
    _append_defect_history(record)
    return record


@router.get("/history", response_model=DefectHistoryResponse, summary="List visual defect inspection history")
def get_defect_history(limit: int = Query(25, ge=1, le=200)) -> DefectHistoryResponse:
    items = _list_defect_history(limit=limit)
    return DefectHistoryResponse(total=len(items), results=items)


@router.get("/images/{filename}", summary="Serve a saved defect heatmap/overlay image")
def get_defect_image(filename: str) -> FileResponse:
    if not SAFE_IMAGE_FILENAME.match(filename):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid defect image identifier.")
    path = get_settings().project_root / "backend" / "storage" / "defects" / filename
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Defect overlay image not found.")
    return FileResponse(path, media_type="image/jpeg")
