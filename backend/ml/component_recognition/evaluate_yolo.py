"""Evaluate a trained YOLO model on a held-out split and record real metrics.

Writes JSON results to `docs/reports/component_recognition_eval.json`.
Never fabricates precision, recall, mAP50, or mAP50-95 values.
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
REPORT_PATH = PROJECT_ROOT / "docs" / "reports" / "component_recognition_eval.json"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate YOLO component recognition model.")
    parser.add_argument(
        "--weights",
        type=Path,
        default=PROJECT_ROOT / "models" / "component_detection" / "best.pt",
    )
    parser.add_argument("--data", type=Path, required=True, help="Path to YOLO data.yaml")
    parser.add_argument("--split", type=str, default="test", choices=["val", "test"])
    parser.add_argument("--imgsz", type=int, default=640)
    return parser.parse_args()


def main() -> None:
    try:
        from ultralytics import YOLO
    except ImportError:
        print(
            "Error: ultralytics is not installed. Run: pip install -r backend/requirements-cv.txt",
            file=sys.stderr,
        )
        sys.exit(1)

    args = parse_args()
    if not args.weights.is_file():
        print(f"Error: Weights not found at {args.weights}", file=sys.stderr)
        sys.exit(1)
    if not args.data.is_file():
        print(f"Error: data.yaml not found at {args.data}", file=sys.stderr)
        sys.exit(1)

    model = YOLO(str(args.weights))
    metrics = model.val(data=str(args.data), split=args.split, imgsz=args.imgsz)

    report = {
        "module": "component_recognition",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "weights": str(args.weights),
        "data_yaml": str(args.data),
        "split": args.split,
        "imgsz": args.imgsz,
        "classes": model.names,
        "metrics": {
            "precision": round(float(metrics.box.mp), 4),
            "recall": round(float(metrics.box.mr), 4),
            "mAP50": round(float(metrics.box.map50), 4),
            "mAP50_95": round(float(metrics.box.map), 4),
        },
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\nSaved genuine evaluation report to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
