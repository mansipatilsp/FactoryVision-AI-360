export interface ComponentModelInfo {
  ultralytics_installed: boolean;
  model_loaded: boolean;
  custom_weights_present: boolean;
  custom_weights_path: string;
  active_model_name: string;
  is_custom_automotive_model: boolean;
  readiness:
    | 'custom_weights_ready'
    | 'pretrained_coco_fallback_only'
    | 'missing_ultralytics';
  classes: string[];
  note: string;
}

export interface DetectionItem {
  class_id: number;
  label: string;
  confidence: number;
  bbox_xyxy: [number, number, number, number];
}

export interface MissingComponentItem {
  label: string;
  expected: number;
  detected: number;
  missing: number;
}

export interface ComponentDetectionResult {
  detection_id: string;
  timestamp: string;
  source: 'upload' | 'webcam';
  filename: string;
  model_name: string;
  is_custom_automotive_model: boolean;
  confidence_threshold: number;
  image_width: number;
  image_height: number;
  inference_time_ms: number;
  total_detected: number;
  detections: DetectionItem[];
  counts: Record<string, number>;
  expected_counts: Record<string, number> | null;
  missing_components: MissingComponentItem[];
  annotated_image_url: string | null;
  warning: string | null;
}

export interface ComponentHistoryResponse {
  total: number;
  results: ComponentDetectionResult[];
}
