"""Evaluate Module 3 defect detection baseline on labeled test folders and record real metrics.

Expects `<test_root>/good/` for normal samples and any other subdirectories for defective samples.
Writes JSON report to `docs/reports/defect_detection_eval.json` (never fabricates metrics).
"""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import List, Tuple

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[3]
MODELS_DIR = PROJECT_ROOT / "models" / "defect_detection"
REPORT_PATH = PROJECT_ROOT / "docs" / "reports" / "defect_detection_eval.json"
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def _roc_auc_binary(y_true: List[int], y_scores: List[float]) -> float | None:
    pos = [s for y, s in zip(y_true, y_scores) if y == 1]
    neg = [s for y, s in zip(y_true, y_scores) if y == 0]
    if not pos or not neg:
        return None
    wins = 0.0
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1.0
            elif p == n:
                wins += 0.5
    return round(wins / (len(pos) * len(neg)), 4)


def _score_image(path: Path, mean_map: np.ndarray, std_map: np.ndarray, size: int) -> float:
    img = Image.open(path).convert("RGB").resize((size, size), Image.Resampling.BILINEAR)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    z_map = (np.abs(arr - mean_map) / std_map).mean(axis=-1).reshape(-1)
    top_k = max(1, int(z_map.size * 0.05))
    return float(np.sort(z_map)[-top_k:].mean())


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate lightweight anomaly baseline.")
    parser.add_argument("--test-root", type=Path, required=True, help="Path to test/ folder containing good/ and defect subfolders")
    args = parser.parse_args()

    npz_path = MODELS_DIR / "reference_baseline.npz"
    meta_path = MODELS_DIR / "reference_baseline.meta.json"
    if not npz_path.is_file() or not meta_path.is_file():
        print("Error: Baseline not trained yet. Run train_anomaly_baseline.py first.", file=sys.stderr)
        sys.exit(1)
    if not args.test_root.is_dir():
        print(f"Error: Test directory not found: {args.test_root}", file=sys.stderr)
        sys.exit(1)

    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    data = np.load(npz_path)
    mean_map = data["mean_map"]
    std_map = data["std_map"]
    size = int(meta["image_size"])
    threshold = float(meta["threshold"])

    samples: List[Tuple[Path, int]] = []
    for sub in sorted(p for p in args.test_root.iterdir() if p.is_dir()):
        label = 0 if sub.name.lower() == "good" else 1
        for img_path in sorted(p for p in sub.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS):
            samples.append((img_path, label))

    if not samples:
        print("Error: No test images found.", file=sys.stderr)
        sys.exit(1)

    y_true: List[int] = []
    y_pred: List[int] = []
    y_scores: List[float] = []

    for path, label in samples:
        score = _score_image(path, mean_map, std_map, size)
        y_true.append(label)
        y_scores.append(score)
        y_pred.append(1 if score >= threshold else 0)

    tp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 1)
    tn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 0)
    fp = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 0 and yp == 1)
    fn = sum(1 for yt, yp in zip(y_true, y_pred) if yt == 1 and yp == 0)

    accuracy = (tp + tn) / len(y_true)
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    report = {
        "module": "defect_detection",
        "model_type": meta["model_type"],
        "dataset_label": meta["dataset_label"],
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "test_root": str(args.test_root),
        "threshold": threshold,
        "total_images": len(y_true),
        "metrics": {
            "accuracy": round(accuracy, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1, 4),
            "roc_auc": _roc_auc_binary(y_true, y_scores),
        },
        "confusion_matrix": {"tn": tn, "fp": fp, "fn": fn, "tp": tp},
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\nSaved genuine evaluation report to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
