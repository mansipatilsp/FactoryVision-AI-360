"""Pydantic schemas for Module 2 (Intelligent Assembly Verification)."""

from datetime import datetime
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


class AssemblyConfigCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=300)
    expected_components: Dict[str, int] = Field(min_length=1)
    allow_unexpected: bool = False

    @field_validator("expected_components")
    @classmethod
    def validate_expected(cls, value: Dict[str, int]) -> Dict[str, int]:
        cleaned: Dict[str, int] = {}
        for k, v in value.items():
            key = k.strip().lower()
            if not key:
                raise ValueError("Component names must be non-empty.")
            if v < 0:
                raise ValueError(f"Expected count for '{k}' cannot be negative.")
            cleaned[key] = v
        if not cleaned:
            raise ValueError("At least one expected component is required.")
        return cleaned


class AssemblyConfig(AssemblyConfigCreate):
    config_id: str
    is_default: bool = False
    created_at: datetime


class ComponentDiscrepancy(BaseModel):
    label: str
    expected: int
    detected: int
    difference: int  # detected - expected (negative = missing, positive = excess/unexpected)
    issue: Literal["missing", "excess", "unexpected"]


class AssemblyVerifyRequest(BaseModel):
    product_id: str = Field(default="PROD-UNSPECIFIED", min_length=1, max_length=64)
    config_id: Optional[str] = None
    expected_components: Optional[Dict[str, int]] = None
    allow_unexpected: bool = False
    detected_counts: Dict[str, int]
    source_detection_id: Optional[str] = None
    inspector_notes: str = Field(default="", max_length=500)

    @field_validator("detected_counts")
    @classmethod
    def validate_detected(cls, value: Dict[str, int]) -> Dict[str, int]:
        cleaned: Dict[str, int] = {}
        for k, v in value.items():
            key = k.strip().lower()
            if not key:
                raise ValueError("Component names must be non-empty.")
            if v < 0:
                raise ValueError(f"Detected count for '{k}' cannot be negative.")
            cleaned[key] = v
        return cleaned


class AssemblyInspectionRecord(BaseModel):
    inspection_id: str
    timestamp: datetime
    product_id: str
    config_id: Optional[str]
    config_name: str
    source_detection_id: Optional[str]
    status: Literal["PASS", "FAIL"]
    expected_components: Dict[str, int]
    detected_components: Dict[str, int]
    allow_unexpected: bool
    missing_components: List[ComponentDiscrepancy]
    excess_components: List[ComponentDiscrepancy]
    unexpected_components: List[ComponentDiscrepancy]
    compliance_score_percent: float = Field(ge=0.0, le=100.0)
    report_summary: str
    inspector_notes: str


class AssemblyHistoryResponse(BaseModel):
    total: int
    results: List[AssemblyInspectionRecord]
