"""Configurable rule-based engine and JSON persistence for Module 2 (Assembly Verification).

Uses local JSON / JSONL storage until PostgreSQL + SQLAlchemy arrive in Phase 5.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import uuid

from app.core.config import get_settings
from app.schemas.assembly import (
    AssemblyConfig,
    AssemblyConfigCreate,
    AssemblyInspectionRecord,
    ComponentDiscrepancy,
)


def _storage_dir() -> Path:
    path = get_settings().project_root / "backend" / "storage" / "assembly"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _configs_file() -> Path:
    return _storage_dir() / "configs.json"


def _history_file() -> Path:
    return _storage_dir() / "history.jsonl"


def _default_configs() -> List[AssemblyConfig]:
    now = datetime.now(timezone.utc)
    return [
        AssemblyConfig(
            config_id="cfg_wheel_hub_v1",
            name="Wheel Hub Fastener Assembly (Example Rule)",
            description="Sample configurable rule: 4 lug bolts, 4 nuts, and 4 washers. Editable for your custom dataset.",
            expected_components={"bolt": 4, "nut": 4, "washer": 4},
            allow_unexpected=False,
            is_default=True,
            created_at=now,
        ),
        AssemblyConfig(
            config_id="cfg_bracket_v1",
            name="Engine Bracket Sub-Assembly (Example Rule)",
            description="Sample configurable rule: 1 engine_part, 2 bolts, 2 screws, and 1 gear.",
            expected_components={"engine_part": 1, "bolt": 2, "screw": 2, "gear": 1},
            allow_unexpected=False,
            is_default=True,
            created_at=now,
        ),
    ]


def list_configs() -> List[AssemblyConfig]:
    cfg_path = _configs_file()
    if not cfg_path.is_file():
        defaults = _default_configs()
        cfg_path.write_text(
            json.dumps([c.model_dump(mode="json") for c in defaults], indent=2),
            encoding="utf-8",
        )
        return defaults

    raw_items = json.loads(cfg_path.read_text(encoding="utf-8"))
    return [AssemblyConfig.model_validate(item) for item in raw_items]


def get_config(config_id: str) -> Optional[AssemblyConfig]:
    for cfg in list_configs():
        if cfg.config_id == config_id:
            return cfg
    return None


def create_config(payload: AssemblyConfigCreate) -> AssemblyConfig:
    configs = list_configs()
    new_cfg = AssemblyConfig(
        config_id=f"cfg_{uuid.uuid4().hex[:8]}",
        name=payload.name.strip(),
        description=payload.description.strip(),
        expected_components=payload.expected_components,
        allow_unexpected=payload.allow_unexpected,
        is_default=False,
        created_at=datetime.now(timezone.utc),
    )
    configs.append(new_cfg)
    _configs_file().write_text(
        json.dumps([c.model_dump(mode="json") for c in configs], indent=2),
        encoding="utf-8",
    )
    return new_cfg


def delete_config(config_id: str) -> bool:
    configs = list_configs()
    remaining = [c for c in configs if c.config_id != config_id]
    if len(remaining) == len(configs):
        return False
    _configs_file().write_text(
        json.dumps([c.model_dump(mode="json") for c in remaining], indent=2),
        encoding="utf-8",
    )
    return True


def evaluate_assembly(
    expected_components: Dict[str, int],
    detected_components: Dict[str, int],
    allow_unexpected: bool = False,
) -> Tuple[
    str,
    List[ComponentDiscrepancy],
    List[ComponentDiscrepancy],
    List[ComponentDiscrepancy],
    float,
]:
    """Compare detected component counts against expected rules.

    Returns (status, missing, excess, unexpected, compliance_score_percent).
    """
    exp = {k.strip().lower(): int(v) for k, v in expected_components.items()}
    det = {k.strip().lower(): int(v) for k, v in detected_components.items()}

    missing: List[ComponentDiscrepancy] = []
    excess: List[ComponentDiscrepancy] = []
    unexpected: List[ComponentDiscrepancy] = []

    total_expected = sum(exp.values())
    matched_units = 0

    for label, expected_qty in exp.items():
        actual_qty = det.get(label, 0)
        matched_units += min(expected_qty, actual_qty)
        if actual_qty < expected_qty:
            missing.append(
                ComponentDiscrepancy(
                    label=label,
                    expected=expected_qty,
                    detected=actual_qty,
                    difference=actual_qty - expected_qty,
                    issue="missing",
                )
            )
        elif actual_qty > expected_qty:
            excess.append(
                ComponentDiscrepancy(
                    label=label,
                    expected=expected_qty,
                    detected=actual_qty,
                    difference=actual_qty - expected_qty,
                    issue="excess",
                )
            )

    for label, actual_qty in det.items():
        if label not in exp and actual_qty > 0:
            unexpected.append(
                ComponentDiscrepancy(
                    label=label,
                    expected=0,
                    detected=actual_qty,
                    difference=actual_qty,
                    issue="unexpected",
                )
            )

    fail_reasons = bool(missing) or bool(excess) or (bool(unexpected) and not allow_unexpected)
    verdict = "FAIL" if fail_reasons else "PASS"

    if total_expected > 0:
        penalty = sum(u.detected for u in unexpected) if not allow_unexpected else 0
        raw_score = max(0.0, (matched_units - penalty) / total_expected) * 100.0
        compliance = round(min(100.0, raw_score), 1)
    else:
        compliance = 100.0 if verdict == "PASS" else 0.0

    return verdict, missing, excess, unexpected, compliance


def build_report_summary(record: AssemblyInspectionRecord) -> str:
    if record.status == "PASS":
        return (
            f"Product {record.product_id} PASSED '{record.config_name}' "
            f"({record.compliance_score_percent:.1f}% compliance). All expected components verified."
        )
    parts: List[str] = []
    if record.missing_components:
        details = ", ".join(f"{m.label} (-{abs(m.difference)})" for m in record.missing_components)
        parts.append(f"Missing: {details}")
    if record.excess_components:
        details = ", ".join(f"{e.label} (+{e.difference})" for e in record.excess_components)
        parts.append(f"Excess count: {details}")
    if record.unexpected_components and not record.allow_unexpected:
        details = ", ".join(f"{u.label} ({u.detected})" for u in record.unexpected_components)
        parts.append(f"Unexpected: {details}")
    return (
        f"Product {record.product_id} FAILED '{record.config_name}' "
        f"({record.compliance_score_percent:.1f}% compliance). " + " | ".join(parts)
    )


def append_history(record: AssemblyInspectionRecord) -> None:
    with _history_file().open("a", encoding="utf-8") as f:
        f.write(record.model_dump_json() + "\n")


def list_history(limit: int = 30) -> List[AssemblyInspectionRecord]:
    path = _history_file()
    if not path.is_file():
        return []
    records: List[AssemblyInspectionRecord] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw:
            continue
        try:
            records.append(AssemblyInspectionRecord.model_validate(json.loads(raw)))
        except Exception:
            continue
    records.reverse()
    return records[: max(1, min(limit, 200))]
