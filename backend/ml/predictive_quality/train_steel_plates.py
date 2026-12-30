"""Train and benchmark 7-class fault classifiers on Steel Plates Faults (UCI #198).

Official source: https://archive.ics.uci.edu/dataset/198/steel+plates+faults
License: CC BY 4.0 (verify on UCI page).
Note: Real steel manufacturing superficial defect features (27 measurements, 7 classes).
Used as a transferable industrial multi-class defect benchmark — not automotive-specific.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

try:
    from xgboost import XGBClassifier
except ImportError:
    XGBClassifier = None

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = PROJECT_ROOT / "datasets" / "predictive_quality" / "steel_plates_raw"
MODELS_DIR = PROJECT_ROOT / "models" / "quality_prediction"
REPORT_PATH = PROJECT_ROOT / "docs" / "reports" / "steel_plates_eval.json"

TARGET_COLS = ["Pastry", "Z_Scratch", "K_Scatch", "Stains", "Dirtiness", "Bumps", "Other_Faults"]


def main() -> None:
    data_path = RAW_DIR / "Faults.NNA"
    names_path = RAW_DIR / "Faults27x7_var"
    if not data_path.is_file() or not names_path.is_file():
        print(f"Error: Steel Plates Faults files missing under {RAW_DIR}", file=sys.stderr)
        sys.exit(1)

    col_names = [line.strip() for line in names_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    df = pd.read_csv(data_path, sep=r"\s+", header=None, names=col_names)

    feature_cols = [c for c in col_names if c not in TARGET_COLS]
    X = df[feature_cols].copy()
    y_idx = np.argmax(df[TARGET_COLS].values, axis=1)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_idx, test_size=0.2, random_state=42, stratify=y_idx
    )

    candidates = {
        "Logistic Regression (balanced)": Pipeline(
            [("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42))]
        ),
        "Random Forest (balanced)": RandomForestClassifier(
            n_estimators=250, max_depth=16, class_weight="balanced", random_state=42, n_jobs=-1
        ),
    }
    if XGBClassifier is not None:
        candidates["XGBoost (multi:softprob)"] = XGBClassifier(
            n_estimators=220,
            max_depth=5,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=2,
        )

    results = []
    trained = {}
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        acc = float(accuracy_score(y_test, y_pred))
        macro_f1 = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
        weighted_f1 = float(f1_score(y_test, y_pred, average="weighted", zero_division=0))
        results.append(
            {
                "model": name,
                "accuracy": round(acc, 4),
                "macro_f1": round(macro_f1, 4),
                "weighted_f1": round(weighted_f1, 4),
                "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
            }
        )
        trained[name] = (model, y_pred)
        print(f"{name:<32} | Acc={acc:.4f} | Macro-F1={macro_f1:.4f} | Weighted-F1={weighted_f1:.4f}")

    best = max(results, key=lambda r: (r["macro_f1"], r["weighted_f1"]))
    best_model, best_pred = trained[best["model"]]

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": best_model, "features": feature_cols, "classes": TARGET_COLS}, MODELS_DIR / "steel_plates_best.joblib")

    report = {
        "module": "predictive_quality_multiclass",
        "dataset": "Steel Plates Faults (UCI #198)",
        "dataset_note": "Real industrial steel surface fault measurements (7 classes). Transferable benchmark — not automobile-specific.",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "rows": int(len(df)),
        "features": int(len(feature_cols)),
        "missing_values": int(df.isna().sum().sum()),
        "classes": TARGET_COLS,
        "class_distribution": {cls: int((y_idx == i).sum()) for i, cls in enumerate(TARGET_COLS)},
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "best_model": best["model"],
        "best_metrics": best,
        "comparison": results,
        "per_class_report": classification_report(y_test, best_pred, target_names=TARGET_COLS, output_dict=True, zero_division=0),
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Best model: {best['model']} -> saved report to {REPORT_PATH}")


if __name__ == "__main__":
    main()
