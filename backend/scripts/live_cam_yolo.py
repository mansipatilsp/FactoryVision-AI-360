"""Real-time MacBook webcam inspection using OpenCV + lightweight Ultralytics YOLO.

Supports three modes:
  1. Component Recognition (default): loads `models/component_detection/best.pt`
     (falls back to `yolo11n.pt` COCO ONLY if `--allow-coco-fallback` is passed, with a clear warning).
  2. Defect Detection (`--mode defects`): loads `models/defect_detection/best.pt`.
  3. Custom weights (`--weights path/to/best.pt`).

Optional live assembly check:
  --expected '{"bolt": 4, "nut": 4}'  -> displays live PASS / FAIL overlay!

Controls inside the OpenCV window:
  s : Save current annotated snapshot to `backend/storage/live_snapshots/`
  q : Quit

MacBook Air M4 (8 GB RAM) notes:
  - Requires GUI OpenCV (`pip install opencv-python ultralytics`, NOT headless).
  - Auto-selects Apple Silicon `mps`, CUDA `0`, or `cpu`.
  - Uses `imgsz=640` by default to keep FPS smooth and RAM low.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
import time
from typing import Dict, List, Optional, Tuple

PROJECT_ROOT = Path(__file__).resolve().parents[2]
COMPONENT_WEIGHTS = PROJECT_ROOT / "models" / "component_detection" / "best.pt"
DEFECT_WEIGHTS = PROJECT_ROOT / "models" / "defect_detection" / "best.pt"
SNAPSHOT_DIR = PROJECT_ROOT / "backend" / "storage" / "live_snapshots"


def select_device(requested: str) -> str:
    if requested != "auto":
        return requested
    try:
        import torch

        if torch.cuda.is_available():
            return "0"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
    except ImportError:
        pass
    return "cpu"


def resolve_weights(
    mode: str,
    explicit_weights: Optional[Path],
    allow_coco_fallback: bool,
) -> Tuple[str, bool]:
    """Return (weights_path_or_name, is_custom_model)."""
    if explicit_weights is not None:
        if not explicit_weights.is_file():
            raise FileNotFoundError(f"Explicit weights not found: {explicit_weights}")
        return str(explicit_weights), True

    target = DEFECT_WEIGHTS if mode == "defects" else COMPONENT_WEIGHTS
    if target.is_file():
        return str(target), True

    if mode == "components" and allow_coco_fallback:
        return "yolo11n.pt", False

    raise FileNotFoundError(
        f"Custom weights not found at {target}. "
        + (
            "Train custom weights first or pass --allow-coco-fallback to smoke-test webcam + YOLO with generic COCO classes."
            if mode == "components"
            else "Train defect YOLO weights first and save to models/defect_detection/best.pt."
        )
    )


def evaluate_live_counts(
    detected_counts: Dict[str, int],
    expected_counts: Dict[str, int],
    allow_unexpected: bool = False,
) -> Tuple[str, List[str]]:
    """Return ('PASS'|'FAIL', list_of_short_issue_strings) for live HUD overlay."""
    det = {k.strip().lower(): int(v) for k, v in detected_counts.items()}
    exp = {k.strip().lower(): int(v) for k, v in expected_counts.items()}

    issues: List[str] = []
    for label, target in exp.items():
        actual = det.get(label, 0)
        if actual < target:
            issues.append(f"MISSING {label}: {actual}/{target}")
        elif actual > target:
            issues.append(f"EXCESS {label}: {actual}/{target}")

    if not allow_unexpected:
        for label, actual in det.items():
            if label not in exp and actual > 0:
                issues.append(f"UNEXPECTED {label}: {actual}")

    return ("FAIL" if issues else "PASS"), issues


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Live OpenCV + YOLO webcam detector for FactoryVision AI 360.")
    parser.add_argument("--mode", choices=["components", "defects"], default="components")
    parser.add_argument("--weights", type=Path, default=None, help="Optional explicit path to YOLO .pt weights")
    parser.add_argument("--camera-index", type=int, default=0, help="Webcam index (default: 0 for MacBook camera)")
    parser.add_argument("--imgsz", type=int, default=640, help="YOLO inference resolution (default: 640)")
    parser.add_argument("--conf", type=float, default=0.35, help="Confidence threshold (default: 0.35)")
    parser.add_argument("--device", type=str, default="auto", help="auto, mps, cpu, or CUDA index")
    parser.add_argument(
        "--expected",
        type=str,
        default=None,
        help='Optional JSON expected counts for live PASS/FAIL check, e.g. \'{"bolt": 4, "nut": 4}\'',
    )
    parser.add_argument("--allow-unexpected", action="store_true", help="Do not fail live check on extra classes")
    parser.add_argument(
        "--allow-coco-fallback",
        action="store_true",
        help="Allow generic yolo11n.pt COCO weights for pipeline smoke-testing (NOT automotive parts)",
    )
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()

    expected_counts: Optional[Dict[str, int]] = None
    if args.expected:
        try:
            parsed = json.loads(args.expected)
            if not isinstance(parsed, dict):
                raise ValueError("must be a JSON object")
            expected_counts = {str(k): int(v) for k, v in parsed.items()}
        except Exception as exc:
            print(f"Error: Invalid --expected JSON: {exc}", file=sys.stderr)
            sys.exit(1)

    try:
        weights, is_custom = resolve_weights(args.mode, args.weights, args.allow_coco_fallback)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    try:
        import cv2
        from ultralytics import YOLO
    except ImportError as exc:
        print(
            f"Error: Missing dependency ({exc}). On macOS run:\n"
            "  pip install -r backend/requirements-cv.txt\n"
            "  pip uninstall -y opencv-python-headless && pip install opencv-python",
            file=sys.stderr,
        )
        sys.exit(1)

    device = select_device(args.device)
    print(f"Loading YOLO weights: {weights} | device={device} | mode={args.mode} | imgsz={args.imgsz}")
    if not is_custom:
        print(
            "WARNING: Running generic COCO pretrained yolo11n.pt (NOT trained on nuts, bolts, screws, gears, or defects). "
            "Use this only to verify your MacBook camera + YOLO pipeline."
        )

    model = YOLO(weights)
    cap = cv2.VideoCapture(args.camera_index)
    if not cap.isOpened():
        print(
            f"Error: Could not open camera index {args.camera_index}.\n"
            "On macOS, grant Camera access to Terminal / VS Code in System Settings -> Privacy & Security -> Camera.",
            file=sys.stderr,
        )
        sys.exit(1)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)

    window_title = f"FactoryVision AI 360 - Live {args.mode.title()} Inspection"
    print("Live camera running. Controls: [s] Save snapshot  |  [q] Quit")

    prev_t = time.perf_counter()
    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                print("Warning: Failed to read frame from webcam.")
                break

            results = model.predict(
                source=frame,
                conf=args.conf,
                imgsz=args.imgsz,
                device=device,
                verbose=False,
            )

            annotated = frame.copy()
            counts: Dict[str, int] = {}

            if results:
                r0 = results[0]
                names = r0.names or {}
                annotated = r0.plot()
                if r0.boxes is not None:
                    for b in r0.boxes:
                        cls_id = int(b.cls[0].item())
                        label = str(names.get(cls_id, f"cls_{cls_id}")) if isinstance(names, dict) else str(names[cls_id])
                        counts[label] = counts.get(label, 0) + 1

            now = time.perf_counter()
            fps = 1.0 / max(now - prev_t, 1e-6)
            prev_t = now

            # Draw compact industrial HUD header
            hud_h = 84 if expected_counts else 60
            cv2.rectangle(annotated, (10, 10), (540, 10 + hud_h), (7, 11, 20), -1)
            cv2.rectangle(annotated, (10, 10), (540, 10 + hud_h), (34, 211, 238), 1)

            count_str = ", ".join(f"{k}:{v}" for k, v in sorted(counts.items())) or "none"
            tag = "CUSTOM" if is_custom else "COCO-FALLBACK"
            cv2.putText(
                annotated,
                f"FPS: {fps:.1f} | {args.mode.upper()} | {tag}",
                (20, 32),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (34, 211, 238),
                2,
            )
            cv2.putText(
                annotated,
                f"Counts: {count_str}"[:58],
                (20, 56),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (226, 232, 240),
                1,
            )

            if expected_counts is not None:
                verdict, issues = evaluate_live_counts(counts, expected_counts, args.allow_unexpected)
                color = (16, 185, 129) if verdict == "PASS" else (63, 63, 244)  # BGR green/red
                status_text = f"ASM: {verdict}" + (f" ({'; '.join(issues[:2])})" if issues else " (OK)")
                cv2.putText(
                    annotated,
                    status_text[:60],
                    (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    color,
                    2,
                )

            cv2.imshow(window_title, annotated)
            key = cv2.waitKey(1) & 0xFF
            if key == ord("q"):
                break
            elif key == ord("s"):
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                out = SNAPSHOT_DIR / f"live_{args.mode}_{ts}.jpg"
                cv2.imwrite(str(out), annotated, [cv2.IMWRITE_JPEG_QUALITY, 92])
                print(f"Saved snapshot: {out}")
    finally:
        cap.release()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
