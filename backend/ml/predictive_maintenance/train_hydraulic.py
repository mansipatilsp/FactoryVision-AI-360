"""Train & benchmark multi-fault diagnostics on UCI #447 Hydraulic Systems dataset.

Official source: https://archive.ics.uci.edu/dataset/447/condition+monitoring+of+hydraulic+systems
License: CC BY 4.0 (verify on UCI page).

Summarizes each 60-second load cycle across all 17 multi-rate sensors (PS1-PS6,
EPS1, FS1-FS2, TS1-TS4, VS1 vibration, CE, CP, SE) using mean/std/min/max
statistics (68 compact features — fast & low-RAM on 8 GB M4).

Evaluates 4 real degradation targets on a stratified 80/20 held-out test split:
  - cooler_condition (3, 20, 100 %)
  - valve_condition (73, 80, 90, 100 %)
  - internal_pump_leakage (0=none, 1=weak, 2=severe)
  - hydraulic_accumulator (90, 100, 115, 130 bar)
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[3]
RAW_DIR = PROJECT_ROOT / "datasets" / "predictive_maintenance" / "hydraulic_raw"
REPORT_PATH = PROJECT_ROOT / "docs" / "reports" / "hydraulic_systems_eval.json"

SENSOR_FILES = [
    "PS1", "PS2", "PS3", "PS4", "PS5", "PS6",
    "EPS1", "FS1", "FS2",
    "TS1", "TS2", "TS3", "TS4",
    "VS1", "CE", "CP", "SE",
]
TARGET_NAMES = [
    "cooler_condition",
    "valve_condition",
    "internal_pump_leakage",
    "hydraulic_accumulator",
]


def _load_summary_features() -> pd.DataFrame:
    blocks = []
    for name in SENSOR_FILES:
        path = RAW_DIR / f"{name}.txt"
        arr = np.loadtxt(path, dtype=np.float32)
        blocks.append(
            pd.DataFrame(
                {
                    f"{name}_mean": arr.mean(axis=1),
                    f"{name}_std": arr.std(axis=1),
                    f"{name}_min": arr.min(axis=1),
                    f"{name}_max": arr.max(axis=1),
                }
            )
        )
    return pd.concat(blocks, axis=1)


def main() -> None:
    profile_path = RAW_DIR / "profile.txt"
    if not profile_path.is_file():
        print(f"Error: profile.txt missing under {RAW_DIR}", file=sys.stderr)
        sys.exit(1)

    print("Loading & summarizing 17 multi-rate hydraulic sensor matrices...")
    X = _load_summary_features()
    profile = np.loadtxt(profile_path, dtype=int)
    print(f"Feature matrix: {X.shape} | Profile: {profile.shape}")

    target_reports = {}
    for idx, tname in enumerate(TARGET_NAMES):
        y = profile[:, idx]
        X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

        models = {
            "Logistic Regression (balanced)": Pipeline(
                [("sc", StandardScaler()), ("clf", LogisticRegression(max_iter=2000, class_weight="balanced", random_state=42))]
            ),
            "Random Forest (balanced)": RandomForestClassifier(
                n_estimators=200, max_depth=14, class_weight="balanced", random_state=42, n_jobs=-1
            ),
        }
        rows = []
        for mname, model in models.items():
            model.fit(X_tr, y_tr)
            pred = model.predict(X_te)
            acc = float(accuracy_score(y_te, pred))
            mf1 = float(f1_score(y_te, pred, average="macro", zero_division=0))
            rows.append({"model": mname, "accuracy": round(acc, 4), "macro_f1": round(mf1, 4)})
        best = max(rows, key=lambda r: (r["macro_f1"], r["accuracy"]))
        target_reports[tname] = {
            "classes": sorted(int(c) for c in np.unique(y)),
            "best_model": best["model"],
            "best_accuracy": best["accuracy"],
            "best_macro_f1": best["macro_f1"],
            "comparison": rows,
        }
        print(f"[{tname:<22}] Best={best['model']} | Acc={best['accuracy']:.4f} | Macro-F1={best['macro_f1']:.4f}")

    report = {
        "module": "predictive_maintenance_hydraulic",
        "dataset": "Condition Monitoring of Hydraulic Systems (UCI #447)",
        "dataset_note": "Real multi-rate hydraulic test-rig sensor data (pressure, flow, temp, vibration, power). Industrial benchmark — not automotive factory line data.",
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "cycles": int(X.shape[0]),
        "summary_features": int(X.shape[1]),
        "targets": target_reports,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Saved report -> {REPORT_PATH}")


if __name__ == "__main__":
    main()
