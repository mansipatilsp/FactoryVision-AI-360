"""Cross-dataset surface defect benchmark on official KolektorSDD2 (KSDD2).

Official source: https://www.vicos.si/resources/kolektorsdd2/
License: CC BY-NC-SA 4.0 (non-commercial academic use).
Uses the official `train/` (246 pos / 2,085 neg) and `test/` (110 pos / 894 neg) split.
Applies the same aspect-preserving high-pass + gradient + spatial patch features
used on KolektorSDD for a clean apples-to-apples cross-dataset comparison.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import List, Tuple

import numpy as np
from PIL import Image, ImageFilter
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = PROJECT_ROOT / "datasets" / "defect_detection" / "kolektorsdd2" / "raw"
REPORT_PATH = PROJECT_ROOT / "docs" / "reports" / "kolektorsdd2_eval.json"


def extract_features(img_path: Path) -> np.ndarray:
    img = Image.open(img_path).convert("L").resize((192, 512), Image.Resampling.BILINEAR)
    arr = np.asarray(img, dtype=np.float32) / 255.0

    gx = np.abs(np.diff(arr, axis=1, prepend=arr[:, :1]))
    gy = np.abs(np.diff(arr, axis=0, prepend=arr[:1, :]))
    grad = np.sqrt(gx * gx + gy * gy)

    smooth = np.asarray(img.filter(ImageFilter.GaussianBlur(radius=4)), dtype=np.float32) / 255.0
    hp = arr - smooth
    hp_abs = np.abs(hp)

    feats = [
        arr.mean(), arr.std(), np.percentile(arr, 1), np.percentile(arr, 5), np.percentile(arr, 95), np.percentile(arr, 99),
        grad.mean(), grad.std(), np.percentile(grad, 95), np.percentile(grad, 99), np.percentile(grad, 99.7), grad.max(),
        hp_abs.mean(), hp_abs.std(), np.percentile(hp_abs, 99), np.percentile(hp_abs, 99.7), hp_abs.max(),
        np.percentile(hp, 0.3), np.percentile(hp, 99.7),
    ]

    p_grad_max, p_hp_max, p_std = [], [], []
    for r in range(0, 512, 64):
        for c in range(0, 192, 64):
            p_grad_max.append(float(np.percentile(grad[r:r + 64, c:c + 64], 99.5)))
            p_hp_max.append(float(np.percentile(hp_abs[r:r + 64, c:c + 64], 99.5)))
            p_std.append(float(arr[r:r + 64, c:c + 64].std()))

    p_grad_max_a, p_hp_max_a, p_std_a = np.array(p_grad_max), np.array(p_hp_max), np.array(p_std)
    feats.extend([
        p_grad_max_a.max(), np.percentile(p_grad_max_a, 90), p_grad_max_a.max() - np.median(p_grad_max_a), p_grad_max_a.std(),
        p_hp_max_a.max(), np.percentile(p_hp_max_a, 90), p_hp_max_a.max() - np.median(p_hp_max_a), p_hp_max_a.std(),
        p_std_a.max(), p_std_a.max() - np.median(p_std_a), p_std_a.std(),
    ])
    return np.asarray(feats, dtype=np.float32)


def load_split(split_dir: Path) -> Tuple[np.ndarray, np.ndarray]:
    X: List[np.ndarray] = []
    y: List[int] = []
    for img_path in sorted(split_dir.glob("*.png")):
        if img_path.stem.endswith("_GT"):
            continue
        mask_path = img_path.with_name(f"{img_path.stem}_GT.png")
        if not mask_path.is_file():
            continue
        label = int(np.asarray(Image.open(mask_path)).max() > 0)
        X.append(extract_features(img_path))
        y.append(label)
    return np.asarray(X, dtype=np.float32), np.asarray(y, dtype=int)


def main() -> None:
    train_dir = RAW_DIR / "train"
    test_dir = RAW_DIR / "test"
    if not train_dir.is_dir() or not test_dir.is_dir():
        print(f"Error: Expected train/ and test/ under {RAW_DIR}", file=sys.stderr)
        sys.exit(1)

    print("Extracting patch/gradient features from official KolektorSDD2 train/test splits...")
    X_tr, y_tr = load_split(train_dir)
    X_te, y_te = load_split(test_dir)
    print(f"Train: {len(y_tr)} ({y_tr.sum()} defective) | Test: {len(y_te)} ({y_te.sum()} defective)")

    candidates = {
        "Patch/Gradient LogisticRegression (balanced)": Pipeline(
            [("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42))]
        ),
        "Patch/Gradient RandomForest (balanced)": RandomForestClassifier(
            n_estimators=250, max_depth=12, class_weight="balanced", random_state=42, n_jobs=-1
        ),
    }

    results = []
    for name, model in candidates.items():
        model.fit(X_tr, y_tr)
        prob = model.predict_proba(X_te)[:, 1]
        pred = (prob >= 0.5).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_te, pred).ravel()
        row = {
            "model": name,
            "accuracy": round(float(accuracy_score(y_te, pred)), 4),
            "precision": round(float(precision_score(y_te, pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_te, pred, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_te, pred, zero_division=0)), 4),
            "roc_auc": round(float(roc_auc_score(y_te, prob)), 4),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        }
        results.append(row)
        print(f"{name:<45} | Acc={row['accuracy']:.4f} | P={row['precision']:.4f} | R={row['recall']:.4f} | F1={row['f1_score']:.4f} | AUC={row['roc_auc']:.4f} | CM=({tn},{fp},{fn},{tp})")

    best = max(results, key=lambda r: (r["f1_score"], r["roc_auc"]))
    report = {
        "module": "defect_detection_ksdd2",
        "dataset": "KolektorSDD2 (ViCoS Lab — general industrial surface defects)",
        "dataset_note": "Official train/test split (not automotive-specific). License: CC BY-NC-SA 4.0.",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "train_total": int(len(y_tr)),
        "train_defective": int(y_tr.sum()),
        "test_total": int(len(y_te)),
        "test_defective": int(y_te.sum()),
        "features": int(X_tr.shape[1]),
        "best_model": best["model"],
        "best_metrics": best,
        "comparison": results,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
