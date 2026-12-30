"""Pydantic schemas for Module 3 (Visual Defect Detection)."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class DefectModelInfoResponse(BaseModel):
    readiness: Literal["custom_yolo_ready", "anomaly_baseline_ready", "not_trained"]
    active_mode: Literal["custom_yolo", "anomaly_baseline", "none"]
    active_model_name: str
    custom_yolo_present: bool
    ultralytics_installed: bool
    anomaly_baseline_present: bool
    supported_classes: List[str]
    dataset_note: str
    note: str


class DefectFindingItem(BaseModel):
    label: str
    confidence: float = Field(ge=0.0, le=1.0)
    bbox_xyxy: Optional[List[float]] = None


class DefectInspectionRecord(BaseModel):
    inspection_id: str
    timestamp: datetime
    source: Literal["upload", "webcam"]
    filename: str
    model_mode: Literal["custom_yolo", "anomaly_baseline"]
    model_name: str
    dataset_label: str
    classification: Literal["normal", "defective"]
    severity: Literal["none", "low", "medium", "high"]
    anomaly_score: Optional[float]
    threshold: Optional[float]
    supported_classes: List[str]
    findings: List[DefectFindingItem]
    inference_time_ms: float
    overlay_image_url: Optional[str] = None
    disclaimer: str


class DefectHistoryResponse(BaseModel):
    total: int
    results: List[DefectInspectionRecord]
