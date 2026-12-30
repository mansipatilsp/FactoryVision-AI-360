"""Lightweight YOLO training/fine-tuning script for FactoryVision AI 360.

Optimized for MacBook Air M4 (8 GB RAM):
- Defaults to nano architecture (`yolo11n.pt`)
- Small image resolution (`imgsz=640`)
- Conservative batch size (`batch=8`, workers=2)
- Automatically selects Apple Silicon `mps`, CUDA `0`, or `cpu`

Copies best trained weights to `models/component_detection/best.pt` so the
FastAPI inference service automatically picks up the custom model.
"""

import argparse
from pathlib import Path
import shutil
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODELS_DIR = PROJECT_ROOT / "models" / "component_detection"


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fine-tune lightweight YOLO for automotive components.")
    parser.add_argument("--data", type=Path, required=True, help="Path to YOLO data.yaml")
    parser.add_argument("--base-model", type=str, default="yolo11n.pt", help="Pretrained base weights (default: yolo11n.pt)")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--device", type=str, default="auto", help="auto, mps, cpu, or CUDA index")
    parser.add_argument("--project", type=Path, default=PROJECT_ROOT / "models" / "component_detection" / "runs")
    parser.add_argument("--name", type=str, default="automotive_yolo")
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
    if not args.data.is_file():
        print(f"Error: data.yaml not found at {args.data}", file=sys.stderr)
        sys.exit(1)

    device = select_device(args.device)
    print(f"Training {args.base_model} | device={device} | imgsz={args.imgsz} | batch={args.batch} | epochs={args.epochs}")

    model = YOLO(args.base_model)
    results = model.train(
        data=str(args.data),
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        workers=args.workers,
        device=device,
        project=str(args.project),
        name=args.name,
        exist_ok=True,
        cache=False,  # Conserve RAM on 8 GB machines
    )

    save_dir = Path(results.save_dir)
    best_weights = save_dir / "weights" / "best.pt"
    if best_weights.is_file():
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        target = MODELS_DIR / "best.pt"
        shutil.copy2(best_weights, target)
        print(f"\nCopied best weights to: {target}")
        print("Restart or refresh FastAPI — Module 1 will load this custom automotive model automatically.")
    else:
        print(f"\nWarning: Expected best.pt not found at {best_weights}", file=sys.stderr)


if __name__ == "__main__":
    main()
