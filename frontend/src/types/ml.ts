export interface ModelEvalMetrics {
  model: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  roc_auc: number;
  confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
}

export interface FeatureImportanceItem {
  feature: string;
  importance: number;
}

export interface MLModelInfo {
  ready: boolean;
  best_model: string | null;
  dataset: string;
  dataset_note: string;
  best_metrics: ModelEvalMetrics | null;
  comparison: ModelEvalMetrics[];
  feature_importance: FeatureImportanceItem[];
  top_input_sensors?: string[];
  eda?: Record<string, unknown>;
}

export interface MaintenancePredictionResult {
  prediction_id: string;
  timestamp: string;
  machine_id: string;
  failure_probability: number;
  failure_risk_percent: number;
  health_status: 'Healthy' | 'Warning' | 'Critical';
  model_used: string;
  alert_generated: boolean;
  feature_importance: FeatureImportanceItem[];
  is_simulated_input: boolean;
}

export interface MaintenanceAlert {
  alert_id: string;
  timestamp: string;
  machine_id: string;
  severity: 'Warning' | 'Critical';
  failure_risk_percent: number;
  message: string;
  is_simulated: boolean;
}

export interface QualityPredictionResult {
  prediction_id: string;
  timestamp: string;
  product_id: string;
  quality_fail_probability: number;
  quality_risk_percent: number;
  predicted_outcome: 'PASS_LIKELY' | 'FAIL_RISK';
  risk_category: 'Low Risk' | 'Medium Risk' | 'High Risk';
  model_used: string;
  provided_sensors: number;
  total_model_sensors: number;
  feature_importance: FeatureImportanceItem[];
  dataset_note: string;
}

export interface SensorReading {
  timestamp: string;
  machine_id: string;
  machine_name: string;
  machine_type: 'L' | 'M' | 'H';
  air_temperature_k: number;
  process_temperature_k: number;
  rotational_speed_rpm: number;
  torque_nm: number;
  tool_wear_min: number;
  vibration_mm_s: number;
  machine_load_pct: number;
  pressure_bar: number;
  operating_hours: number;
  production_speed_upm: number;
  is_simulated: boolean;
  data_source: string;
}
