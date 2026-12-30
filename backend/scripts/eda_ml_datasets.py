"""Standalone Exploratory Data Analysis (EDA) script for AI4I 2020 and SECOM datasets.

Produces genuine JSON EDA summaries from the downloaded raw UCI files:
  - docs/reports/eda_ai4i2020.json
  - docs/reports/eda_secom.json

Does not modify raw files and never fabricates statistics.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any, Dict

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORTS_DIR = PROJECT_ROOT / "docs" / "reports"
AI4I_RAW = PROJECT_ROOT / "datasets" / "predictive_maintenance" / "raw" / "ai4i2020.csv"
SECOM_RAW_DIR = PROJECT_ROOT / "datasets" / "predictive_quality" / "raw"

AI4I_NUMERIC = [
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
]
AI4I_LEAKAGE_FLAGS = ["TWF", "HDF", "PWF", "OSF", "RNF"]


def run_eda_ai4i() -> Dict[str, Any]:
    if not AI4I_RAW.is_file():
        raise FileNotFoundError(
            f"AI4I 2020 raw file missing at {AI4I_RAW}. "
            "Run: python backend/scripts/download_ml_datasets.py --dataset ai4i"
        )

    df = pd.read_csv(AI4I_RAW)
    summary_stats: Dict[str, Dict[str, float]] = {}
    for col in AI4I_NUMERIC:
        s = df[col].dropna()
        summary_stats[col] = {
            "mean": round(float(s.mean()), 3),
            "std": round(float(s.std()), 3),
            "min": round(float(s.min()), 3),
            "median": round(float(s.median()), 3),
            "max": round(float(s.max()), 3),
        }

    target_counts = df["Machine failure"].value_counts().sort_index().to_dict()
    corr_with_target = {
        col: round(float(df[col].corr(df["Machine failure"])), 4)
        for col in AI4I_NUMERIC
    }

    report: Dict[str, Any] = {
        "dataset": "AI4I 2020 Predictive Maintenance Dataset (UCI #601)",
        "source_note": "Published synthetic industrial milling dataset reflecting realistic failure modes.",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "shape": {"rows": int(df.shape[0]), "columns": int(df.shape[1])},
        "columns": list(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "total_missing_cells": int(df.isna().sum().sum()),
        "machine_type_counts": {str(k): int(v) for k, v in df["Type"].value_counts().to_dict().items()},
        "target_distribution": {
            "healthy_0": int(target_counts.get(0, 0)),
            "failure_1": int(target_counts.get(1, 0)),
            "failure_rate_percent": round(float(df["Machine failure"].mean() * 100.0), 2),
        },
        "failure_mode_counts_eda_only_dropped_from_training": {
            flag: int(df[flag].sum()) for flag in AI4I_LEAKAGE_FLAGS if flag in df.columns
        },
        "numeric_summary": summary_stats,
        "pearson_correlation_with_machine_failure": corr_with_target,
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out = REPORTS_DIR / "eda_ai4i2020.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"[AI4I 2020] rows={report['shape']['rows']} | cols={report['shape']['columns']} | missing={report['total_missing_cells']} | fail_rate={report['target_distribution']['failure_rate_percent']}% -> {out}")
    return report


def run_eda_secom() -> Dict[str, Any]:
    data_file = SECOM_RAW_DIR / "secom.data"
    labels_file = SECOM_RAW_DIR / "secom_labels.data"
    if not data_file.is_file() or not labels_file.is_file():
        raise FileNotFoundError(
            f"SECOM raw files missing under {SECOM_RAW_DIR}. "
            "Run: python backend/scripts/download_ml_datasets.py --dataset secom"
        )

    X = pd.read_csv(data_file, sep=r"\s+", header=None)
    X.columns = [f"sensor_{i}" for i in range(X.shape[1])]
    labels_df = pd.read_csv(labels_file, sep=r"\s+", header=None)
    # SECOM encodes -1 = pass, 1 = fail
    y = (labels_df.iloc[:, 0].astype(int).values == 1).astype(int)

    missing_frac = X.isna().mean()
    zero_var_cols = int((X.std(skipna=True).fillna(0.0) == 0.0).sum())
    top_missing = [
        {"feature": col, "missing_percent": round(float(val * 100.0), 2)}
        for col, val in missing_frac.sort_values(ascending=False).head(10).items()
    ]

    report: Dict[str, Any] = {
        "dataset": "SECOM Manufacturing Dataset (UCI #179)",
        "source_note": (
            "Real semiconductor manufacturing sensor dataset used as a transferable "
            "industrial quality-prediction benchmark — NOT automobile-specific data."
        ),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "shape": {"rows": int(X.shape[0]), "features": int(X.shape[1])},
        "total_missing_cells": int(X.isna().sum().sum()),
        "overall_missing_percent": round(float(X.isna().mean().mean() * 100.0), 2),
        "features_over_40pct_missing": int((missing_frac > 0.40).sum()),
        "features_zero_variance": zero_var_cols,
        "top_10_missing_features": top_missing,
        "target_distribution": {
            "pass_0": int((y == 0).sum()),
            "fail_1": int((y == 1).sum()),
            "fail_rate_percent": round(float(np.mean(y) * 100.0), 2),
        },
        "duplicate_feature_rows": int(X.duplicated().sum()),
    }

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    out = REPORTS_DIR / "eda_secom.json"
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(
        f"[SECOM]     rows={report['shape']['rows']} | features={report['shape']['features']} | "
        f"missing={report['overall_missing_percent']}% | >40%_miss={report['features_over_40pct_missing']} | "
        f"zero_var={zero_var_cols} | fail_rate={report['target_distribution']['fail_rate_percent']}% -> {out}"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run standalone EDA for AI4I 2020 and/or SECOM.")
    parser.add_argument("--dataset", choices=["ai4i", "secom", "all"], default="all")
    args = parser.parse_args()

    try:
        if args.dataset in ("ai4i", "all"):
            run_eda_ai4i()
        if args.dataset in ("secom", "all"):
            run_eda_secom()
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
