"""Lazy, low-RAM YOLO inference service for Module 1 (AI Component Recognition).

Design guarantees:
- Loads weights lazily only when inference is requested (conserves RAM on 8 GB M4).
- Prefers custom automotive weights at `models/component_detection/best.pt`.
- Clearly reports if only a generic pretrained model is loaded or if `ultralytics`
  is not installed yet — NEVER fabricates detection outputs.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import time
from typing import Dict, List, Optional, Tuple
import uuid

from PIL import Image, ImageDraw, ImageFont

from app.core.config import get_settings


class ModelUnavailableError(RuntimeError):
    """Raised when YOLO inference cannot run due to missing packages or weights."""


@dataclass
class DetectionBox:
    class_id: int
    label: str
    confidence: float
    bbox_xyxy: List[float]  # [x1, y1, x2, y2] in original/resized image pixels


@dataclass
class InferenceResult:
    detection_id: str
    model_name: str
    is_custom_automotive_model: bool
    image_width: int
    image_height: int
    inference_time_ms: float
    detections: List[DetectionBox]
    counts: Dict[str, int]
    annotated_image_path: Optional[Path]


class ComponentDetectorService:
    """Singleton lazy loader for YOLO component detection."""

    def __init__(self) -> None:
        self._model = None
        self._model_path: Optional[Path] = None
        self._model_name: str = "unloaded"
        self._is_custom: bool = False
        self._classes: Dict[int, str] = {}

    @property
    def custom_weights_path(self) -> Path:
        return get_settings().models_dir / "component_detection" / "best.pt"

    @property
    def storage_dir(self) -> Path:
        path = get_settings().project_root / "backend" / "storage" / "detections"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def get_model_status(self) -> dict:
        """Inspect package & weights availability without loading PyTorch into RAM."""
        try:
            import ultralytics  # noqa: F401
            ultralytics_installed = True
        except ImportError:
            ultralytics_installed = False

        custom_exists = self.custom_weights_path.is_file()
        loaded = self._model is not None

        if custom_exists:
            readiness = "custom_weights_ready" if ultralytics_installed else "missing_ultralytics"
            note = "Custom automotive weights found at models/component_detection/best.pt."
        elif ultralytics_installed:
            readiness = "pretrained_coco_fallback_only"
            note = (
                "No custom automotive weights found yet. Train YOLO via "
                "ml/component_recognition/train_yolo.py for nuts, bolts, screws, gears, and engine parts."
            )
        else:
            readiness = "missing_ultralytics"
            note = "Install backend/requirements-cv.txt to enable local YOLO inference."

        return {
            "ultralytics_installed": ultralytics_installed,
            "model_loaded": loaded,
            "custom_weights_present": custom_exists,
            "custom_weights_path": "models/component_detection/best.pt",
            "active_model_name": self._model_name if loaded else ("best.pt" if custom_exists else "yolo11n.pt (fallback)"),
            "is_custom_automotive_model": custom_exists,
            "readiness": readiness,
            "classes": list(self._classes.values()) if self._classes else [],
            "note": note,
        }

    def _ensure_loaded(self, allow_coco_fallback: bool = True) -> None:
        if self._model is not None:
            return

        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise ModelUnavailableError(
                "YOLO runtime (ultralytics) is not installed. "
                "Run: pip install -r backend/requirements-cv.txt"
            ) from exc

        if self.custom_weights_path.is_file():
            target = str(self.custom_weights_path)
            self._model = YOLO(target)
            self._model_path = self.custom_weights_path
            self._model_name = "best.pt (custom automotive)"
            self._is_custom = True
        elif allow_coco_fallback:
            # Uses Ultralytics standard pretrained nano weights ONLY as an explicit pipeline smoke-test.
            target = "yolo11n.pt"
            self._model = YOLO(target)
            self._model_path = None
            self._model_name = "yolo11n.pt (pretrained COCO fallback — NOT automotive-trained)"
            self._is_custom = False
        else:
            raise ModelUnavailableError(
                "Custom automotive model not found at models/component_detection/best.pt."
            )

        raw_names = getattr(self._model, "names", {})
        if isinstance(raw_names, dict):
            self._classes = {int(k): str(v) for k, v in raw_names.items()}
        elif isinstance(raw_names, list):
            self._classes = {i: str(v) for i, v in enumerate(raw_names)}

    def _draw_annotations(self, image: Image.Image, boxes: List[DetectionBox]) -> Image.Image:
        annotated = image.copy().convert("RGB")
        draw = ImageDraw.Draw(annotated)
        font = ImageFont.load_default()

        palette = [
            (34, 211, 238),   # cyan
            (59, 130, 246),   # blue
            (16, 185, 129),   # emerald
            (245, 158, 11),   # amber
            (244, 63, 94),    # rose
        ]

        for box in boxes:
            color = palette[box.class_id % len(palette)]
            x1, y1, x2, y2 = box.bbox_xyxy
            draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
            label_text = f"{box.label} {box.confidence:.2f}"
            text_bbox = draw.textbbox((x1, max(0, y1 - 16)), label_text, font=font)
            draw.rectangle(
                [text_bbox[0] - 2, text_bbox[1] - 2, text_bbox[2] + 4, text_bbox[3] + 2],
                fill=color,
            )
            draw.text((x1, max(0, y1 - 16)), label_text, fill=(7, 11, 20), font=font)

        return annotated

    def predict(
        self,
        image_bytes: bytes,
        confidence_threshold: float = 0.25,
        save_annotated: bool = True,
        allow_coco_fallback: bool = True,
    ) -> InferenceResult:
        """Run YOLO inference on raw uploaded/webcam image bytes."""
        settings = get_settings()
        self._ensure_loaded(allow_coco_fallback=allow_coco_fallback)

        image = Image.open(BytesIO(image_bytes)).convert("RGB")
        max_dim = settings.max_image_size
        if max(image.size) > max_dim:
            image.thumbnail((max_dim, max_dim))

        width, height = image.size
        start = time.perf_counter()
        results = self._model.predict(
            source=image,
            conf=confidence_threshold,
            imgsz=max_dim,
            verbose=False,
        )
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

        boxes: List[DetectionBox] = []
        counts: Dict[str, int] = {}

        if results:
            r0 = results[0]
            names = r0.names or self._classes
            if r0.boxes is not None:
                for b in r0.boxes:
                    cls_id = int(b.cls[0].item())
                    conf = round(float(b.conf[0].item()), 4)
                    xyxy = [round(float(v), 1) for v in b.xyxy[0].tolist()]
                    label = str(names.get(cls_id, f"class_{cls_id}")) if isinstance(names, dict) else str(names[cls_id])
                    boxes.append(DetectionBox(cls_id, label, conf, xyxy))
                    counts[label] = counts.get(label, 0) + 1

        detection_id = uuid.uuid4().hex[:12]
        annotated_path: Optional[Path] = None
        if save_annotated:
            annotated = self._draw_annotations(image, boxes)
            annotated_path = self.storage_dir / f"{detection_id}.jpg"
            annotated.save(annotated_path, format="JPEG", quality=88)

        return InferenceResult(
            detection_id=detection_id,
            model_name=self._model_name,
            is_custom_automotive_model=self._is_custom,
            image_width=width,
            image_height=height,
            inference_time_ms=elapsed_ms,
            detections=boxes,
            counts=counts,
            annotated_image_path=annotated_path,
        )


detector_service = ComponentDetectorService()


def compute_missing_components(
    detected_counts: Dict[str, int], expected_counts: Optional[Dict[str, int]]
) -> List[Dict[str, object]]:
    """Compare detected component counts against expected configuration."""
    if not expected_counts:
        return []

    missing: List[Dict[str, object]] = []
    normalized_detected = {k.strip().lower(): int(v) for k, v in detected_counts.items()}

    for raw_label, raw_expected in expected_counts.items():
        label = raw_label.strip().lower()
        expected = max(0, int(raw_expected))
        actual = normalized_detected.get(label, 0)
        if actual < expected:
            missing.append(
                {
                    "label": raw_label.strip(),
                    "expected": expected,
                    "detected": actual,
                    "missing": expected - actual,
                }
            )
    return missing
