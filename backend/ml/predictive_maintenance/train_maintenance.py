"""Train and compare Predictive Maintenance models on AI4I 2020 (UCI #601).

Leakage prevention:
- Drops `UDI`, `Product ID`, and individual failure flags (`TWF`, `HDF`, `PWF`, `OSF`, `RNF`).
- Performs stratified train/test split BEFORE fitting any preprocessing.
- Handles class imbalance (~3.4% failure rate) using `class_weight="balanced"` and `scale_pos_weight`.
- Compares Logistic Regression (baseline), Random Forest, and XGBoost on Precision, Recall, F1, ROC-AUC.
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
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
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

try:
    from xgboost import XGBClassifier
except ImportError:
    XGBClassifier = None

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_CSV = PROJECT_ROOT / "datasets" / "predictive_maintenance" / "raw" / "ai4i2020.csv"
MODELS_DIR = PROJECT_ROOT / "models" / "predictive_maintenance"
REPORT_PATH = PROJECT_ROOT / "docs" / "reports" / "predictive_maintenance_eval.json"

NUMERIC_FEATURES = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]
CATEGORICAL_FEATURES = ["Type"]
TARGET_COL = "Machine failure"


def _evaluate(name: str, pipe: Pipeline, X_test: pd.DataFrame, y_test: pd.Series) -> Dict[str, Any]:
    y_prob = pipe.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= 0.5).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
    return {
        "model": name,
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def _extract_feature_importance(pipe: Pipeline) -> List[Dict[str, Any]]:
    pre: ColumnTransformer = pipe.named_steps["prep"]
    clf = pipe.named_steps["clf"]
    feature_names = list(pre.get_feature_names_out())

    if hasattr(clf, "feature_importances_"):
        weights = np.asarray(clf.feature_importances_, dtype=float)
    elif hasattr(clf, "coef_"):
        weights = np.abs(np.asarray(clf.coef_[0], dtype=float))
    else:
        return []

    total = float(weights.sum()) or 1.0
    pairs = [
        {"feature": name.replace("num__", "").replace("cat__", ""), "importance": round(float(w / total), 4)}
        for name, w in zip(feature_names, weights)
    ]
    pairs.sort(key=lambda item: item["importance"], reverse=True)
    return pairs[:10]


def main() -> None:
    if not RAW_CSV.is_file():
        print(
            f"Error: AI4I 2020 dataset not found at {RAW_CSV}. "
            "Run: python backend/scripts/download_ml_datasets.py --dataset ai4i",
            file=sys.stderr,
        )
        sys.exit(1)

    df = pd.read_csv(RAW_CSV)
    X = df[NUMERIC_FEATURES + CATEGORICAL_FEATURES].copy()
    y = df[TARGET_COL].astype(int)

    eda = {
        "rows": int(len(df)),
        "missing_values": int(X.isna().sum().sum()),
        "positive_failures": int(y.sum()),
        "failure_rate_percent": round(float(y.mean() * 100.0), 2),
        "machine_type_counts": {str(k): int(v) for k, v in X["Type"].value_counts().to_dict().items()},
    }

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    neg = int((y_train == 0).sum())
    pos = int((y_train == 1).sum())
    scale_pos_weight = round(neg / max(pos, 1), 2)

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL_FEATURES),
        ]
    )

    candidates: Dict[str, Any] = {
        "Logistic Regression (Baseline)": LogisticRegression(
            max_iter=1000, class_weight="balanced", random_state=42
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=12,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),
    }
    if XGBClassifier is not None:
        candidates["XGBoost"] = XGBClassifier(
            n_estimators=200,
            max_depth=5,
            learning_rate=0.08,
            subsample=0.85,
            colsample_bytree=0.85,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=42,
            n_jobs=2,
        )

    results: List[Dict[str, Any]] = []
    trained_pipes: Dict[str, Pipeline] = {}

    for name, estimator in candidates.items():
        pipe = Pipeline([("prep", preprocessor), ("clf", estimator)])
        pipe.fit(X_train, y_train)
        metrics = _evaluate(name, pipe, X_test, y_test)
        results.append(metrics)
        trained_pipes[name] = pipe
        print(f"{name:<32} | F1={metrics['f1_score']:.4f} | Recall={metrics['recall']:.4f} | Prec={metrics['precision']:.4f} | AUC={metrics['roc_auc']:.4f}")

    best_metrics = max(results, key=lambda m: (m["f1_score"], m["roc_auc"]))
    best_name = best_metrics["model"]
    best_pipe = trained_pipes[best_name]
    feature_importance = _extract_feature_importance(best_pipe)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODELS_DIR / "best_model.joblib"
    meta_path = MODELS_DIR / "model_meta.json"
    joblib.dump(best_pipe, model_path)

    report = {
        "module": "predictive_maintenance",
        "dataset": "AI4I 2020 Predictive Maintenance Dataset (UCI #601)",
        "dataset_note": "Published synthetic industrial milling dataset (10,000 rows). Leakage columns (UDI, Product ID, TWF, HDF, PWF, OSF, RNF) dropped.",
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "scale_pos_weight": scale_pos_weight,
        "eda": eda,
        "best_model": best_name,
        "best_metrics": best_metrics,
        "comparison": results,
        "feature_importance": feature_importance,
        "input_features": NUMERIC_FEATURES + CATEGORICAL_FEATURES,
    }
    meta_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nBest model: {best_name} (saved to {model_path})")
    print(f"Report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
