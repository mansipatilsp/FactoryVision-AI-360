"""Pydantic schemas for Module 1 (AI Component Recognition)."""

from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class DetectionItem(BaseModel):
    class_id: int
    label: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox_xyxy: List[float] = Field(min_length=4, max_length=4)


class MissingComponentItem(BaseModel):
    label: str
    expected: int = Field(ge=0)
    detected: int = Field(ge=0)
    missing: int = Field(ge=1)


class ComponentModelInfoResponse(BaseModel):
    ultralytics_installed: bool
    model_loaded: bool
    custom_weights_present: bool
    custom_weights_path: str
    active_model_name: str
    is_custom_automotive_model: bool
    readiness: Literal[
        "custom_weights_ready",
        "pretrained_coco_fallback_only",
        "missing_ultralytics",
    ]
    classes: List[str]
    note: str


class ComponentDetectionResponse(BaseModel):
    detection_id: str
    timestamp: datetime
    source: Literal["upload", "webcam"]
    filename: str
    model_name: str
    is_custom_automotive_model: bool
    confidence_threshold: float
    image_width: int
    image_height: int
    inference_time_ms: float
    total_detected: int
    detections: List[DetectionItem]
    counts: Dict[str, int]
    expected_counts: Optional[Dict[str, int]] = None
    missing_components: List[MissingComponentItem] = Field(default_factory=list)
    annotated_image_url: Optional[str] = None
    warning: Optional[str] = None


class ComponentHistoryResponse(BaseModel):
    total: int
    results: List[ComponentDetectionResponse]
