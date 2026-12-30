"""Standalone anti-leakage preprocessing script for AI4I 2020 and SECOM datasets.

Writes reproducible stratified train/test CSV splits into `datasets/*/processed/`:
  - AI4I 2020: drops ID & direct failure-mode leakage columns (UDI, Product ID, TWF, HDF, PWF, OSF, RNF).
  - SECOM: splits FIRST, then computes >40% missingness filter, zero-variance drop,
           and median imputation strictly on the training split.

Preserves raw files untouched in `datasets/*/raw/`.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import pandas as pd
from sklearn.model_selection import train_test_split

PROJECT_ROOT = Path(__file__).resolve().parents[2]
AI4I_RAW = PROJECT_ROOT / "datasets" / "predictive_maintenance" / "raw" / "ai4i2020.csv"
AI4I_OUT = PROJECT_ROOT / "datasets" / "predictive_maintenance" / "processed"
SECOM_RAW_DIR = PROJECT_ROOT / "datasets" / "predictive_quality" / "raw"
SECOM_OUT = PROJECT_ROOT / "datasets" / "predictive_quality" / "processed"

AI4I_FEATURES = [
    "Type",
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]
AI4I_DROPPED = ["UDI", "Product ID", "TWF", "HDF", "PWF", "OSF", "RNF"]


def preprocess_ai4i(test_size: float = 0.2, random_state: int = 42) -> None:
    if not AI4I_RAW.is_file():
        raise FileNotFoundError(
            f"AI4I 2020 raw file missing at {AI4I_RAW}. "
            "Run: python backend/scripts/download_ml_datasets.py --dataset ai4i"
        )

    df = pd.read_csv(AI4I_RAW)
    X = df[AI4I_FEATURES].copy()
    y = df["Machine failure"].astype(int).rename("Machine failure")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    AI4I_OUT.mkdir(parents=True, exist_ok=True)
    X_train.to_csv(AI4I_OUT / "X_train.csv", index=False)
    X_test.to_csv(AI4I_OUT / "X_test.csv", index=False)
    y_train.to_csv(AI4I_OUT / "y_train.csv", index=False)
    y_test.to_csv(AI4I_OUT / "y_test.csv", index=False)

    manifest = {
        "dataset": "AI4I 2020 Predictive Maintenance Dataset (UCI #601)",
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "test_size": test_size,
        "random_state": random_state,
        "stratified": True,
        "dropped_columns_leakage_prevention": AI4I_DROPPED,
        "kept_features": AI4I_FEATURES,
        "train_rows": int(len(X_train)),
        "test_rows": int(len(X_test)),
        "train_failure_rate_percent": round(float(y_train.mean() * 100.0), 2),
        "test_failure_rate_percent": round(float(y_test.mean() * 100.0), 2),
    }
    (AI4I_OUT / "preprocessing_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"[AI4I 2020] Saved train={len(X_train)}, test={len(X_test)}, features={len(AI4I_FEATURES)} -> {AI4I_OUT}")


def preprocess_secom(
    test_size: float = 0.2,
    missing_threshold: float = 0.40,
    random_state: int = 42,
) -> None:
    data_file = SECOM_RAW_DIR / "secom.data"
    labels_file = SECOM_RAW_DIR / "secom_labels.data"
    if not data_file.is_file() or not labels_file.is_file():
        raise FileNotFoundError(
            f"SECOM raw files missing under {SECOM_RAW_DIR}. "
            "Run: python backend/scripts/download_ml_datasets.py --dataset secom"
        )

    X_raw = pd.read_csv(data_file, sep=r"\s+", header=None)
    X_raw.columns = [f"sensor_{i}" for i in range(X_raw.shape[1])]
    labels_df = pd.read_csv(labels_file, sep=r"\s+", header=None)
    # Preserve binary target semantics: SECOM -1 -> 0 (pass), 1 -> 1 (fail/risk)
    y = pd.Series((labels_df.iloc[:, 0].astype(int).values == 1).astype(int), name="quality_fail")

    # STEP 1: Split BEFORE fitting any missingness filter, variance filter, or imputer
    X_train_raw, X_test_raw, y_train, y_test = train_test_split(
        X_raw, y, test_size=test_size, random_state=random_state, stratify=y
    )

    # STEP 2: Drop high-missingness columns (computed on train only)
    missing_frac = X_train_raw.isna().mean()
    after_missing = list(missing_frac[missing_frac <= missing_threshold].index)

    # STEP 3: Impute remaining NaNs with train-set medians
    train_medians = X_train_raw[after_missing].median()
    X_train_imp = X_train_raw[after_missing].fillna(train_medians)
    X_test_imp = X_test_raw[after_missing].fillna(train_medians)

    # STEP 4: Drop zero-variance columns (computed on train only)
    non_constant = list(X_train_imp.columns[X_train_imp.std() > 0.0])
    X_train_clean = X_train_imp[non_constant]
    X_test_clean = X_test_imp[non_constant]

    SECOM_OUT.mkdir(parents=True, exist_ok=True)
    X_train_clean.to_csv(SECOM_OUT / "X_train.csv", index=False)
    X_test_clean.to_csv(SECOM_OUT / "X_test.csv", index=False)
    y_train.to_csv(SECOM_OUT / "y_train.csv", index=False)
    y_test.to_csv(SECOM_OUT / "y_test.csv", index=False)

    manifest = {
        "dataset": "SECOM Manufacturing Dataset (UCI #179)",
        "dataset_note": (
            "Real semiconductor manufacturing benchmark used for transferable quality-risk "
            "prediction — NOT automobile-specific training data."
        ),
        "processed_at": datetime.now(timezone.utc).isoformat(),
        "test_size": test_size,
        "random_state": random_state,
        "stratified": True,
        "split_before_imputation": True,
        "missing_threshold": missing_threshold,
        "raw_features": int(X_raw.shape[1]),
        "dropped_high_missing": int(X_raw.shape[1] - len(after_missing)),
        "dropped_zero_variance": int(len(after_missing) - len(non_constant)),
        "kept_features": int(len(non_constant)),
        "train_rows": int(len(X_train_clean)),
        "test_rows": int(len(X_test_clean)),
        "train_fail_rate_percent": round(float(y_train.mean() * 100.0), 2),
        "test_fail_rate_percent": round(float(y_test.mean() * 100.0), 2),
    }
    (SECOM_OUT / "preprocessing_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        f"[SECOM]     Saved train={len(X_train_clean)}, test={len(X_test_clean)}, "
        f"features={X_raw.shape[1]}->{len(non_constant)} "
        f"(dropped {manifest['dropped_high_missing']} missing, {manifest['dropped_zero_variance']} const) -> {SECOM_OUT}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Preprocess AI4I 2020 and/or SECOM with strict anti-leakage splits.")
    parser.add_argument("--dataset", choices=["ai4i", "secom", "all"], default="all")
    args = parser.parse_args()

    try:
        if args.dataset in ("ai4i", "all"):
            preprocess_ai4i()
        if args.dataset in ("secom", "all"):
            preprocess_secom()
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
