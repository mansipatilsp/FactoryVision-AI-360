export interface AssemblyConfig {
  config_id: string;
  name: string;
  description: string;
  expected_components: Record<string, number>;
  allow_unexpected: boolean;
  is_default: boolean;
  created_at: string;
}

export interface ComponentDiscrepancy {
  label: string;
  expected: number;
  detected: number;
  difference: number;
  issue: 'missing' | 'excess' | 'unexpected';
}

export interface AssemblyInspectionRecord {
  inspection_id: string;
  timestamp: string;
  product_id: string;
  config_id: string | null;
  config_name: string;
  source_detection_id: string | null;
  status: 'PASS' | 'FAIL';
  expected_components: Record<string, number>;
  detected_components: Record<string, number>;
  allow_unexpected: boolean;
  missing_components: ComponentDiscrepancy[];
  excess_components: ComponentDiscrepancy[];
  unexpected_components: ComponentDiscrepancy[];
  compliance_score_percent: number;
  report_summary: string;
  inspector_notes: string;
}

export interface AssemblyHistoryResponse {
  total: number;
  results: AssemblyInspectionRecord[];
}
