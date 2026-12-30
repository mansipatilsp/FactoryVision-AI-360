"""Lightweight JSONL persistence for Phase 2 detection history.

Replaced by PostgreSQL + SQLAlchemy tables in Phase 5 without changing API schemas.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import List

from app.core.config import get_settings
from app.schemas.components import ComponentDetectionResponse


def _history_file() -> Path:
    path = get_settings().project_root / "backend" / "storage" / "detections" / "history.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def append_detection(record: ComponentDetectionResponse) -> None:
    """Append a verified detection result to the local JSONL log."""
    history_path = _history_file()
    with history_path.open("a", encoding="utf-8") as f:
        f.write(record.model_dump_json() + "\n")


def list_detections(limit: int = 25) -> List[ComponentDetectionResponse]:
    """Return the most recent detection records, newest first."""
    history_path = _history_file()
    if not history_path.is_file():
        return []

    records: List[ComponentDetectionResponse] = []
    for line in history_path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw:
            continue
        try:
            records.append(ComponentDetectionResponse.model_validate(json.loads(raw)))
        except Exception:
            # Skip any malformed legacy line without crashing history view.
            continue

    records.reverse()
    return records[: max(1, min(limit, 200))]
