"""Module 2: Intelligent Assembly Verification REST API endpoints."""

from datetime import datetime, timezone
from typing import List
import uuid

from fastapi import APIRouter, HTTPException, Query, status

from app.schemas.assembly import (
    AssemblyConfig,
    AssemblyConfigCreate,
    AssemblyHistoryResponse,
    AssemblyInspectionRecord,
    AssemblyVerifyRequest,
)
from app.services.assembly_engine import (
    append_history,
    build_report_summary,
    create_config,
    delete_config,
    evaluate_assembly,
    get_config,
    list_configs,
    list_history,
)

router = APIRouter(prefix="/assembly", tags=["Assembly Verification (Module 2)"])


@router.get("/configs", response_model=List[AssemblyConfig], summary="List assembly verification rules")
def get_assembly_configs() -> List[AssemblyConfig]:
    return list_configs()


@router.post(
    "/configs",
    response_model=AssemblyConfig,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new expected assembly configuration",
)
def add_assembly_config(payload: AssemblyConfigCreate) -> AssemblyConfig:
    return create_config(payload)


@router.delete("/configs/{config_id}", summary="Delete an assembly configuration")
def remove_assembly_config(config_id: str) -> dict:
    if not delete_config(config_id):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Assembly configuration '{config_id}' not found.",
        )
    return {"deleted": True, "config_id": config_id}


@router.post(
    "/verify",
    response_model=AssemblyInspectionRecord,
    summary="Verify detected component counts against expected assembly rules",
)
def verify_assembly(payload: AssemblyVerifyRequest) -> AssemblyInspectionRecord:
    if payload.config_id:
        cfg = get_config(payload.config_id)
        if cfg is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Assembly configuration '{payload.config_id}' not found.",
            )
        expected = cfg.expected_components
        allow_unexpected = cfg.allow_unexpected
        config_name = cfg.name
        config_id = cfg.config_id
    elif payload.expected_components:
        expected = payload.expected_components
        allow_unexpected = payload.allow_unexpected
        config_name = "Custom Inline Rule"
        config_id = None
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide either 'config_id' or 'expected_components'.",
        )

    verdict, missing, excess, unexpected, compliance = evaluate_assembly(
        expected_components=expected,
        detected_components=payload.detected_counts,
        allow_unexpected=allow_unexpected,
    )

    record = AssemblyInspectionRecord(
        inspection_id=f"asm_{uuid.uuid4().hex[:10]}",
        timestamp=datetime.now(timezone.utc),
        product_id=payload.product_id.strip(),
        config_id=config_id,
        config_name=config_name,
        source_detection_id=payload.source_detection_id,
        status=verdict,  # type: ignore[arg-type]
        expected_components=expected,
        detected_components=payload.detected_counts,
        allow_unexpected=allow_unexpected,
        missing_components=missing,
        excess_components=excess,
        unexpected_components=unexpected,
        compliance_score_percent=compliance,
        report_summary="",
        inspector_notes=payload.inspector_notes.strip(),
    )
    record.report_summary = build_report_summary(record)
    append_history(record)
    return record


@router.get(
    "/history",
    response_model=AssemblyHistoryResponse,
    summary="List recent assembly verification inspection reports",
)
def get_assembly_history(limit: int = Query(30, ge=1, le=200)) -> AssemblyHistoryResponse:
    items = list_history(limit=limit)
    return AssemblyHistoryResponse(total=len(items), results=items)
