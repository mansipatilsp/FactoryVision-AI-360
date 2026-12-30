"""Train and compare Predictive Quality models on SECOM (UCI #179).

IMPORTANT: SECOM is a SEMICONDUCTOR manufacturing dataset used as a transferable
industrial quality-prediction benchmark — NOT automobile-specific training data.

Anti-leakage pipeline:
- Stratified train/test split FIRST.
- Drop columns with >40% missing values (computed on train only).
- Median imputation + StandardScaler + VarianceThreshold + SelectKBest(f_classif) inside sklearn Pipeline.
- Handles severe class imbalance (~6.6% fail) using `class_weight="balanced"` / `scale_pos_weight`.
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
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import SelectKBest, VarianceThreshold, f_classif
from sklearn.impute import SimpleImputer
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
from sklearn.preprocessing import StandardScaler

try:
    from xgboost import XGBClassifier
except ImportError:
    XGBClassifier = None

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = PROJECT_ROOT / "datasets" / "predictive_quality" / "raw"
MODELS_DIR = PROJECT_ROOT / "models" / "quality_prediction"
REPORT_PATH = PROJECT_ROOT / "docs" / "reports" / "predictive_quality_eval.json"


def _evaluate(name: str, pipe: Pipeline, X_test: pd.DataFrame, y_test: np.ndarray) -> Dict[str, Any]:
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


def _extract_selected_importance(pipe: Pipeline, kept_columns: List[str]) -> List[Dict[str, Any]]:
    vt: VarianceThreshold = pipe.named_steps["var"]
    sel: SelectKBest = pipe.named_steps["select"]
    clf = pipe.named_steps["clf"]

    after_vt = [col for col, keep in zip(kept_columns, vt.get_support()) if keep]
    selected = [col for col, keep in zip(after_vt, sel.get_support()) if keep]

    if hasattr(clf, "feature_importances_"):
        weights = np.asarray(clf.feature_importances_, dtype=float)
    elif hasattr(clf, "coef_"):
        weights = np.abs(np.asarray(clf.coef_[0], dtype=float))
    else:
        return []

    total = float(weights.sum()) or 1.0
    pairs = [
        {"feature": col, "importance": round(float(w / total), 4)}
        for col, w in zip(selected, weights)
    ]
    pairs.sort(key=lambda x: x["importance"], reverse=True)
    return pairs[:12]


def main() -> None:
    data_file = RAW_DIR / "secom.data"
    labels_file = RAW_DIR / "secom_labels.data"
    if not data_file.is_file() or not labels_file.is_file():
        print(
            f"Error: SECOM files not found under {RAW_DIR}. "
            "Run: python backend/scripts/download_ml_datasets.py --dataset secom",
            file=sys.stderr,
        )
        sys.exit(1)

    X_raw = pd.read_csv(data_file, sep=r"\s+", header=None)
    X_raw.columns = [f"sensor_{i}" for i in range(X_raw.shape[1])]
    labels_df = pd.read_csv(labels_file, sep=r"\s+", header=None)
    # SECOM encodes: -1 = pass (0), 1 = fail/risk (1)
    y = (labels_df.iloc[:, 0].astype(int).values == 1).astype(int)

    eda = {
        "rows": int(X_raw.shape[0]),
        "raw_features": int(X_raw.shape[1]),
        "total_missing_cells": int(X_raw.isna().sum().sum()),
        "missing_percent": round(float(X_raw.isna().mean().mean() * 100.0), 2),
        "positive_fails": int(y.sum()),
        "fail_rate_percent": round(float(y.mean() * 100.0), 2),
    }

    X_train_raw, X_test_raw, y_train, y_test = train_test_split(
        X_raw, y, test_size=0.2, random_state=42, stratify=y
    )

    # Compute missingness threshold strictly on training split
    missing_frac = X_train_raw.isna().mean()
    kept_columns = list(missing_frac[missing_frac <= 0.40].index)
    X_train = X_train_raw[kept_columns]
    X_test = X_test_raw[kept_columns]
    eda["features_after_missing_filter"] = len(kept_columns)

    neg = int((y_train == 0).sum())
    pos = int((y_train == 1).sum())
    scale_pos_weight = round(neg / max(pos, 1), 2)

    k_best = min(40, len(kept_columns))

    candidates: Dict[str, Any] = {
        "Logistic Regression (Baseline)": LogisticRegression(
            max_iter=1000, C=0.2, class_weight="balanced", random_state=42
        ),
        "Random Forest": RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            class_weight="balanced",
            random_state=42,
            n_jobs=-1,
        ),
    }
    if XGBClassifier is not None:
        candidates["XGBoost"] = XGBClassifier(
            n_estimators=180,
            max_depth=4,
            learning_rate=0.06,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=scale_pos_weight,
            eval_metric="logloss",
            random_state=42,
            n_jobs=2,
        )

    results: List[Dict[str, Any]] = []
    trained_pipes: Dict[str, Pipeline] = {}

    for name, estimator in candidates.items():
        pipe = Pipeline(
            [
                ("imputer", SimpleImputer(strategy="median")),
                ("var", VarianceThreshold(threshold=0.0)),
                ("scaler", StandardScaler()),
                ("select", SelectKBest(score_func=f_classif, k=k_best)),
                ("clf", estimator),
            ]
        )
        pipe.fit(X_train, y_train)
        metrics = _evaluate(name, pipe, X_test, y_test)
        results.append(metrics)
        trained_pipes[name] = pipe
        print(f"{name:<32} | F1={metrics['f1_score']:.4f} | Recall={metrics['recall']:.4f} | Prec={metrics['precision']:.4f} | AUC={metrics['roc_auc']:.4f}")

    best_metrics = max(results, key=lambda m: (m["roc_auc"], m["f1_score"]))
    best_name = best_metrics["model"]
    best_pipe = trained_pipes[best_name]
    feature_importance = _extract_selected_importance(best_pipe, kept_columns)
    medians = {col: round(float(X_train[col].median()), 4) for col in kept_columns}

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    model_path = MODELS_DIR / "best_model.joblib"
    meta_path = MODELS_DIR / "model_meta.json"
    joblib.dump({"pipeline": best_pipe, "kept_columns": kept_columns, "medians": medians}, model_path)

    report = {
        "module": "predictive_quality",
        "dataset": "SECOM Manufacturing Dataset (UCI #179)",
        "dataset_note": (
            "IMPORTANT: SECOM is a semiconductor manufacturing dataset used here as a "
            "transferable industrial quality-prediction benchmark — NOT automobile-specific data."
        ),
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "scale_pos_weight": scale_pos_weight,
        "selected_k_features": k_best,
        "eda": eda,
        "best_model": best_name,
        "best_metrics": best_metrics,
        "comparison": results,
        "feature_importance": feature_importance,
        "top_input_sensors": [f["feature"] for f in feature_importance[:8]],
    }
    meta_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nBest model: {best_name} (saved to {model_path})")
    print(f"Report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
