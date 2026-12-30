export interface DefectModelInfo {
  readiness: 'custom_yolo_ready' | 'anomaly_baseline_ready' | 'not_trained';
  active_mode: 'custom_yolo' | 'anomaly_baseline' | 'none';
  active_model_name: string;
  custom_yolo_present: boolean;
  ultralytics_installed: boolean;
  anomaly_baseline_present: boolean;
  supported_classes: string[];
  dataset_note: string;
  note: string;
}

export interface DefectFindingItem {
  label: string;
  confidence: number;
  bbox_xyxy: [number, number, number, number] | null;
}

export interface DefectInspectionRecord {
  inspection_id: string;
  timestamp: string;
  source: 'upload' | 'webcam';
  filename: string;
  model_mode: 'custom_yolo' | 'anomaly_baseline';
  model_name: string;
  dataset_label: string;
  classification: 'normal' | 'defective';
  severity: 'none' | 'low' | 'medium' | 'high';
  anomaly_score: number | null;
  threshold: number | null;
  supported_classes: string[];
  findings: DefectFindingItem[];
  inference_time_ms: number;
  overlay_image_url: string | null;
  disclaimer: string;
}

export interface DefectHistoryResponse {
  total: number;
  results: DefectInspectionRecord[];
}
