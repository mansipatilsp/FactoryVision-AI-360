"""Lazy inference & alert service for Module 5 (Predictive Maintenance) and Module 4 (Quality)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from app.core.config import get_settings


class MLModelUnavailableError(RuntimeError):
    """Raised when a trained joblib model artifact is not present yet."""


class PredictiveModelRegistry:
    """Lazy loader for serialized scikit-learn / XGBoost models (low-RAM friendly)."""

    def __init__(self) -> None:
        self._maint_model = None
        self._quality_bundle = None

    @property
    def maint_dir(self) -> Path:
        return get_settings().models_dir / "predictive_maintenance"

    @property
    def quality_dir(self) -> Path:
        return get_settings().models_dir / "quality_prediction"

    def get_maintenance_info(self) -> Dict[str, Any]:
        meta_path = self.maint_dir / "model_meta.json"
        model_path = self.maint_dir / "best_model.joblib"
        if not meta_path.is_file() or not model_path.is_file():
            return {
                "ready": False,
                "best_model": None,
                "dataset": "AI4I 2020 Predictive Maintenance Dataset (UCI #601)",
                "dataset_note": "Published synthetic industrial milling dataset. Train via `ml/predictive_maintenance/train_maintenance.py`.",
                "best_metrics": None,
                "comparison": [],
                "feature_importance": [],
            }
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return {"ready": True, **meta}

    def predict_maintenance(
        self,
        machine_type: str,
        air_temperature_k: float,
        process_temperature_k: float,
        rotational_speed_rpm: int,
        torque_nm: float,
        tool_wear_min: int,
    ) -> Dict[str, Any]:
        info = self.get_maintenance_info()
        if not info["ready"]:
            raise MLModelUnavailableError(
                "Predictive Maintenance model not trained yet. Run download_ml_datasets.py --dataset ai4i and train_maintenance.py."
            )
        import joblib
        import pandas as pd

        if self._maint_model is None:
            self._maint_model = joblib.load(self.maint_dir / "best_model.joblib")

        row = pd.DataFrame(
            [
                {
                    "Air temperature [K]": air_temperature_k,
                    "Process temperature [K]": process_temperature_k,
                    "Rotational speed [rpm]": rotational_speed_rpm,
                    "Torque [Nm]": torque_nm,
                    "Tool wear [min]": tool_wear_min,
                    "Type": machine_type.upper(),
                }
            ]
        )
        prob = float(self._maint_model.predict_proba(row)[0, 1])
        risk_pct = round(prob * 100.0, 2)
        if prob >= 0.65:
            health_status = "Critical"
        elif prob >= 0.30:
            health_status = "Warning"
        else:
            health_status = "Healthy"

        return {
            "failure_probability": round(prob, 4),
            "failure_risk_percent": risk_pct,
            "health_status": health_status,
            "model_used": info["best_model"],
            "feature_importance": info.get("feature_importance", [])[:6],
        }

    def get_quality_info(self) -> Dict[str, Any]:
        meta_path = self.quality_dir / "model_meta.json"
        model_path = self.quality_dir / "best_model.joblib"
        if not meta_path.is_file() or not model_path.is_file():
            return {
                "ready": False,
                "best_model": None,
                "dataset": "SECOM Manufacturing Dataset (UCI #179)",
                "dataset_note": (
                    "SECOM is a semiconductor manufacturing dataset used as a transferable "
                    "industrial quality benchmark — NOT automobile-specific data."
                ),
                "best_metrics": None,
                "comparison": [],
                "feature_importance": [],
                "top_input_sensors": [],
            }
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        return {"ready": True, **meta}

    def predict_quality(self, sensor_values: Dict[str, Optional[float]]) -> Dict[str, Any]:
        info = self.get_quality_info()
        if not info["ready"]:
            raise MLModelUnavailableError(
                "Predictive Quality model not trained yet. Run download_ml_datasets.py --dataset secom and train_quality.py."
            )
        import joblib
        import numpy as np
        import pandas as pd

        if self._quality_bundle is None:
            self._quality_bundle = joblib.load(self.quality_dir / "best_model.joblib")

        pipe = self._quality_bundle["pipeline"]
        kept_columns: List[str] = self._quality_bundle["kept_columns"]
        medians: Dict[str, float] = self._quality_bundle["medians"]

        # Unspecified sensors safely default to training median (and we report how many were provided)
        provided_count = 0
        row_data: Dict[str, float] = {}
        for col in kept_columns:
            raw_val = sensor_values.get(col)
            if raw_val is not None and not np.isnan(float(raw_val)):
                row_data[col] = float(raw_val)
                provided_count += 1
            else:
                row_data[col] = float(medians[col])

        row_df = pd.DataFrame([row_data], columns=kept_columns)
        prob = float(pipe.predict_proba(row_df)[0, 1])

        if prob >= 0.60:
            risk_category = "High Risk"
        elif prob >= 0.30:
            risk_category = "Medium Risk"
        else:
            risk_category = "Low Risk"

        return {
            "quality_fail_probability": round(prob, 4),
            "quality_risk_percent": round(prob * 100.0, 2),
            "predicted_outcome": "FAIL_RISK" if prob >= 0.5 else "PASS_LIKELY",
            "risk_category": risk_category,
            "model_used": info["best_model"],
            "provided_sensors": provided_count,
            "total_model_sensors": len(kept_columns),
            "feature_importance": info.get("feature_importance", [])[:8],
            "dataset_note": info["dataset_note"],
        }


ml_registry = PredictiveModelRegistry()
