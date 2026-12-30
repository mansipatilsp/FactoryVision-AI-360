"""Lazy visual defect inspection service for Module 3.

Supports two legitimate, explicitly labeled backends:
1. Custom trained defect YOLO weights (`models/defect_detection/best.pt`) when `ultralytics` is installed.
2. Lightweight NumPy/Pillow normal-reference anomaly baseline (`models/defect_detection/reference_baseline.npz`).

If neither model artifact exists, raises `DefectModelUnavailableError` instead of fabricating defect outputs.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
import json
from pathlib import Path
import time
from typing import List, Literal, Optional
import uuid

from PIL import Image, ImageDraw, ImageFont

from app.core.config import get_settings


class DefectModelUnavailableError(RuntimeError):
    """Raised when no defect model artifact or required runtime is installed."""


@dataclass
class DefectFinding:
    label: str
    confidence: float
    bbox_xyxy: Optional[List[float]] = None


@dataclass
class DefectInspectionResult:
    inspection_id: str
    model_mode: Literal["custom_yolo", "anomaly_baseline"]
    model_name: str
    dataset_label: str
    classification: Literal["normal", "defective"]
    severity: Literal["none", "low", "medium", "high"]
    anomaly_score: Optional[float]
    threshold: Optional[float]
    supported_classes: List[str]
    findings: List[DefectFinding]
    inference_time_ms: float
    overlay_image_path: Optional[Path]
    disclaimer: str


class DefectInspectorService:
    """Lazy inspector choosing custom YOLO defect model or lightweight anomaly baseline."""

    def __init__(self) -> None:
        self._yolo = None
        self._yolo_classes: List[str] = []

    @property
    def models_dir(self) -> Path:
        return get_settings().models_dir / "defect_detection"

    @property
    def yolo_weights_path(self) -> Path:
        return self.models_dir / "best.pt"

    @property
    def baseline_npz_path(self) -> Path:
        return self.models_dir / "reference_baseline.npz"

    @property
    def baseline_meta_path(self) -> Path:
        return self.models_dir / "reference_baseline.meta.json"

    @property
    def storage_dir(self) -> Path:
        path = get_settings().project_root / "backend" / "storage" / "defects"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_model_status(self) -> dict:
        try:
            import ultralytics  # noqa: F401
            ultralytics_installed = True
        except ImportError:
            ultralytics_installed = False

        yolo_exists = self.yolo_weights_path.is_file()
        baseline_exists = self.baseline_npz_path.is_file() and self.baseline_meta_path.is_file()
        meta = {}
        if baseline_exists:
            meta = json.loads(self.baseline_meta_path.read_text(encoding="utf-8"))

        if yolo_exists and ultralytics_installed:
            readiness = "custom_yolo_ready"
            active_mode = "custom_yolo"
            active_name = "models/defect_detection/best.pt"
            note = "Custom defect YOLO weights ready for localized detection."
        elif baseline_exists:
            readiness = "anomaly_baseline_ready"
            active_mode = "anomaly_baseline"
            active_name = f"reference_baseline ({meta.get('dataset_label', 'custom')})"
            note = meta.get(
                "disclaimer",
                "Normal-reference anomaly baseline detects visual deviations only (not specific scratch/dent labels).",
            )
        else:
            readiness = "not_trained"
            active_mode = "none"
            active_name = "unconfigured"
            note = (
                "No defect model artifact found yet. Train the lightweight anomaly baseline via "
                "`python backend/ml/defect_detection/train_anomaly_baseline.py` or place custom YOLO weights at "
                "`models/defect_detection/best.pt`."
            )

        return {
            "readiness": readiness,
            "active_mode": active_mode,
            "active_model_name": active_name,
            "custom_yolo_present": yolo_exists,
            "ultralytics_installed": ultralytics_installed,
            "anomaly_baseline_present": baseline_exists,
            "supported_classes": meta.get("supported_classes", []) if active_mode == "anomaly_baseline" else self._yolo_classes,
            "dataset_note": "MVTec AD, MVTec AD 2, and KolektorSDD are general industrial surface datasets — not exclusively automotive.",
            "note": note,
        }

    def _severity_from_ratio(self, score: float, threshold: float) -> Literal["none", "low", "medium", "high"]:
        if score < threshold:
            return "none"
        ratio = score / max(threshold, 1e-6)
        if ratio < 1.25:
            return "low"
        if ratio < 1.75:
            return "medium"
        return "high"

    def inspect(self, image_bytes: bytes, confidence_threshold: float = 0.25) -> DefectInspectionResult:
        status = self.get_model_status()
        if status["active_mode"] == "none":
            raise DefectModelUnavailableError(status["note"])

        image = Image.open(BytesIO(image_bytes)).convert("RGB")
        start = time.perf_counter()
        inspection_id = uuid.uuid4().hex[:12]

        if status["active_mode"] == "custom_yolo":
            from ultralytics import YOLO

            if self._yolo is None:
                self._yolo = YOLO(str(self.yolo_weights_path))
                raw_names = getattr(self._yolo, "names", {})
                self._yolo_classes = list(raw_names.values()) if isinstance(raw_names, dict) else [str(n) for n in raw_names]

            max_dim = get_settings().max_image_size
            if max(image.size) > max_dim:
                image.thumbnail((max_dim, max_dim))

            results = self._yolo.predict(source=image, conf=confidence_threshold, imgsz=max_dim, verbose=False)
            elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

            findings: List[DefectFinding] = []
            draw_img = image.copy()
            draw = ImageDraw.Draw(draw_img)
            font = ImageFont.load_default()
            if results and results[0].boxes is not None:
                names = results[0].names
                for b in results[0].boxes:
                    cls_id = int(b.cls[0].item())
                    conf = round(float(b.conf[0].item()), 4)
                    xyxy = [round(float(v), 1) for v in b.xyxy[0].tolist()]
                    label = str(names.get(cls_id, f"defect_{cls_id}")) if isinstance(names, dict) else str(names[cls_id])
                    findings.append(DefectFinding(label=label, confidence=conf, bbox_xyxy=xyxy))
                    draw.rectangle(xyxy, outline=(244, 63, 94), width=3)
                    draw.text((xyxy[0], max(0, xyxy[1] - 14)), f"{label} {conf:.2f}", fill=(244, 63, 94), font=font)

            overlay_path = self.storage_dir / f"{inspection_id}.jpg"
            draw_img.save(overlay_path, format="JPEG", quality=88)

            is_def = len(findings) > 0
            max_conf = max((f.confidence for f in findings), default=0.0)
            sev: Literal["none", "low", "medium", "high"] = (
                "none" if not is_def else ("high" if max_conf >= 0.75 else "medium" if max_conf >= 0.45 else "low")
            )
            return DefectInspectionResult(
                inspection_id=inspection_id,
                model_mode="custom_yolo",
                model_name="best.pt (custom defect YOLO)",
                dataset_label="custom_defect_dataset",
                classification="defective" if is_def else "normal",
                severity=sev,
                anomaly_score=round(max_conf, 4),
                threshold=confidence_threshold,
                supported_classes=self._yolo_classes,
                findings=findings,
                inference_time_ms=elapsed_ms,
                overlay_image_path=overlay_path,
                disclaimer="Only defect classes present in your trained YOLO dataset can be recognized.",
            )

        # Lightweight NumPy/Pillow normal-reference anomaly baseline
        import numpy as np

        meta = json.loads(self.baseline_meta_path.read_text(encoding="utf-8"))
        data = np.load(self.baseline_npz_path)
        mean_map = data["mean_map"]
        std_map = data["std_map"]
        size = int(meta["image_size"])
        threshold = float(meta["threshold"])

        resized = image.resize((size, size), Image.Resampling.BILINEAR)
        arr = np.asarray(resized, dtype=np.float32) / 255.0
        z_map = (np.abs(arr - mean_map) / std_map).mean(axis=-1)
        flat = z_map.reshape(-1)
        top_k = max(1, int(flat.size * 0.05))
        score = float(np.sort(flat)[-top_k:].mean())
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

        # Build crisp heatmap overlay on original resized image
        norm = np.clip((z_map - 1.0) / max(threshold * 1.5, 1.0), 0.0, 1.0)
        heat_rgb = np.zeros((size, size, 3), dtype=np.float32)
        heat_rgb[..., 0] = norm * 255.0  # Red channel highlights high deviation
        heat_rgb[..., 1] = (1.0 - np.abs(norm - 0.5) * 2.0).clip(0, 1) * 180.0
        heat_rgb[..., 2] = (1.0 - norm) * 140.0
        blended = (arr * 255.0 * 0.58 + heat_rgb * 0.42).clip(0, 255).astype(np.uint8)
        overlay_img = Image.fromarray(blended).resize((384, 384), Image.Resampling.BILINEAR)
        overlay_path = self.storage_dir / f"{inspection_id}.jpg"
        overlay_img.save(overlay_path, format="JPEG", quality=88)

        is_def = score >= threshold
        sev = self._severity_from_ratio(score, threshold)
        findings = [DefectFinding(label="surface_anomaly", confidence=round(min(0.99, score / max(threshold * 2, 1e-6)), 4))] if is_def else []

        return DefectInspectionResult(
            inspection_id=inspection_id,
            model_mode="anomaly_baseline",
            model_name=f"reference_baseline ({meta['dataset_label']})",
            dataset_label=str(meta["dataset_label"]),
            classification="defective" if is_def else "normal",
            severity=sev,
            anomaly_score=round(score, 4),
            threshold=round(threshold, 4),
            supported_classes=meta.get("supported_classes", ["normal", "surface_anomaly"]),
            findings=findings,
            inference_time_ms=elapsed_ms,
            overlay_image_path=overlay_path,
            disclaimer=meta.get(
                "disclaimer",
                "Unsupervised anomaly baseline flags general surface deviations — not specific scratch/dent types.",
            ),
        )


defect_inspector = DefectInspectorService()
