"""Train a lightweight normal-reference anomaly baseline for Module 3.

Runs purely with NumPy + Pillow (zero GPU / PyTorch required — ideal for 8 GB M4).
Fits pixel-wise mean & standard deviation over resized grayscale/RGB normal images
from `train/good/` (MVTec AD, MVTec AD 2, KolektorSDD, or custom automotive parts).

Outputs:
  models/defect_detection/reference_baseline.npz
  models/defect_detection/reference_baseline.meta.json
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODELS_DIR = PROJECT_ROOT / "models" / "defect_detection"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def load_image_array(path: Path, size: int) -> np.ndarray:
    img = Image.open(path).convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
    return np.asarray(img, dtype=np.float32) / 255.0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Train lightweight normal-only surface anomaly baseline.")
    parser.add_argument("--normal-dir", type=Path, required=True, help="Directory of normal (good) training images")
    parser.add_argument("--dataset-label", type=str, required=True, help="e.g. 'MVTec AD / metal_nut'")
    parser.add_argument("--size", type=int, default=128, help="Square working resolution (default: 128)")
    parser.add_argument("--threshold-sigma", type=float, default=2.5, help="Std devs above train mean score for anomaly cutoff")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not args.normal_dir.is_dir():
        print(f"Error: Normal image directory not found: {args.normal_dir}", file=sys.stderr)
        sys.exit(1)

    paths = sorted(p for p in args.normal_dir.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
    if len(paths) < 5:
        print(f"Error: Need at least 5 normal images to fit baseline; found {len(paths)}.", file=sys.stderr)
        sys.exit(1)

    stack = np.stack([load_image_array(p, args.size) for p in paths], axis=0)  # (N, H, W, 3)
    mean_map = stack.mean(axis=0)
    std_map = np.maximum(stack.std(axis=0), 0.03)  # Floor prevents exploding z-scores on flat pixels

    # Compute leave-in train anomaly scores (mean of top-5% absolute z-scores per image)
    z_maps = np.abs(stack - mean_map) / std_map
    pixel_scores = z_maps.mean(axis=-1).reshape(len(paths), -1)
    top_k = max(1, int(pixel_scores.shape[1] * 0.05))
    part_scores = np.sort(pixel_scores, axis=1)[:, -top_k:].mean(axis=1)

    mean_score = float(part_scores.mean())
    std_score = float(max(part_scores.std(), 0.05))
    threshold = mean_score + args.threshold_sigma * std_score

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    npz_path = MODELS_DIR / "reference_baseline.npz"
    meta_path = MODELS_DIR / "reference_baseline.meta.json"

    np.savez_compressed(npz_path, mean_map=mean_map, std_map=std_map)

    meta = {
        "model_type": "reference_zscore_baseline",
        "dataset_label": args.dataset_label,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "num_normal_images": len(paths),
        "image_size": args.size,
        "train_score_mean": round(mean_score, 4),
        "train_score_std": round(std_score, 4),
        "threshold": round(threshold, 4),
        "threshold_sigma": args.threshold_sigma,
        "supported_classes": ["normal", "surface_anomaly"],
        "disclaimer": (
            "Unsupervised normal-reference anomaly baseline. Detects general visual deviations "
            "from training normal samples — does NOT distinguish specific scratch vs. dent classes."
        ),
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2))
    print(f"\nSaved baseline to: {npz_path}")


if __name__ == "__main__":
    main()
