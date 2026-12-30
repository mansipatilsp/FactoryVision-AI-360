"""Reproducible supervised patch/gradient defect classifier for KolektorSDD.

Preserves tall aspect ratio (256x512) and extracts local high-pass residual,
finite-difference gradient, and 8x4 spatial patch tail statistics so tiny
industrial surface cracks are not erased by square downsampling.

Group-splits strictly by physical commutator (`kosXX`) to prevent data leakage.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import joblib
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
RAW_DIR = PROJECT_ROOT / "datasets" / "defect_detection" / "kolektorsdd" / "raw"
MODELS_DIR = PROJECT_ROOT / "models" / "defect_detection"
REPORT_PATH = PROJECT_ROOT / "docs" / "reports" / "defect_detection_comparison.json"


def extract_features(img_path: Path) -> np.ndarray:
    img = Image.open(img_path).convert("L").resize((256, 512), Image.Resampling.BILINEAR)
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
        for c in range(0, 256, 64):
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


def main() -> None:
    if not RAW_DIR.is_dir():
        print(f"Error: KolektorSDD raw directory not found at {RAW_DIR}", file=sys.stderr)
        sys.exit(1)

    groups = sorted(p for p in RAW_DIR.iterdir() if p.is_dir() and p.name.startswith("kos"))
    train_groups = {p.name for p in groups[:35]}

    X_tr, y_tr, X_te, y_te = [], [], [], []
    for g in groups:
        for img_path in sorted(g.glob("*.jpg")):
            mask_path = img_path.with_name(f"{img_path.stem}_label.bmp")
            if not mask_path.is_file():
                continue
            label = int(np.asarray(Image.open(mask_path)).max() > 0)
            vec = extract_features(img_path)
            if g.name in train_groups:
                X_tr.append(vec); y_tr.append(label)
            else:
                X_te.append(vec); y_te.append(label)

    X_tr_a, y_tr_a = np.asarray(X_tr), np.asarray(y_tr)
    X_te_a, y_te_a = np.asarray(X_te), np.asarray(y_te)

    candidates = {
        "Patch/Gradient LogisticRegression (balanced)": Pipeline(
            [("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42))]
        ),
        "Patch/Gradient RandomForest (balanced)": RandomForestClassifier(
            n_estimators=300, max_depth=8, class_weight="balanced", random_state=42, n_jobs=-1
        ),
    }

    best_name, best_model, best_f1 = "", None, -1.0
    results = []
    for name, model in candidates.items():
        model.fit(X_tr_a, y_tr_a)
        prob = model.predict_proba(X_te_a)[:, 1]
        pred = (prob >= 0.5).astype(int)
        tn, fp, fn, tp = confusion_matrix(y_te_a, pred).ravel()
        f1 = float(f1_score(y_te_a, pred, zero_division=0))
        row = {
            "model": name,
            "accuracy": round(float(accuracy_score(y_te_a, pred)), 4),
            "precision": round(float(precision_score(y_te_a, pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_te_a, pred, zero_division=0)), 4),
            "f1_score": round(f1, 4),
            "roc_auc": round(float(roc_auc_score(y_te_a, prob)), 4),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        }
        results.append(row)
        print(f"{name:<45} | F1={row['f1_score']:.4f} | P={row['precision']:.4f} | R={row['recall']:.4f} | AUC={row['roc_auc']:.4f}")
        if f1 > best_f1:
            best_f1, best_name, best_model = f1, name, model

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, MODELS_DIR / "patch_defect_classifier.joblib")
    print(f"Saved best model ({best_name}) -> {MODELS_DIR / 'patch_defect_classifier.joblib'}")

    if REPORT_PATH.is_file():
        existing = json.loads(REPORT_PATH.read_text(encoding="utf-8"))
        existing["experiment_2_supervised_patch_gradient"] = results
        existing["evaluated_at"] = datetime.now(timezone.utc).isoformat()
        REPORT_PATH.write_text(json.dumps(existing, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
