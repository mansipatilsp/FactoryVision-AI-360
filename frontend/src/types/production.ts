export interface ProductionOverview {
  database_backend: string;
  is_simulated_notice: string;
  metrics: {
    total_produced: number;
    total_inspected: number;
    total_defective: number;
    defect_percentage: number;
    quality_pass_rate_percent: number;
    production_efficiency_percent: number;
    total_downtime_minutes: number;
    active_machines: number;
    open_critical_alerts: number;
    estimated_wastage_units: number;
  };
  record_counts: Record<string, number>;
}

export interface ProductionAnalytics {
  is_simulated: boolean;
  daily_trends: Array<{
    date: string;
    produced: number;
    inspected: number;
    defective: number;
    downtime_minutes: number;
  }>;
  machine_breakdown: Array<{
    machine_code: string;
    name: string;
    status: string;
    is_simulated: boolean;
    produced: number;
    defective: number;
    downtime_minutes: number;
  }>;
  batches: Array<{
    batch_code: string;
    product_name: string;
    target_quantity: number;
    completed_quantity: number;
    defect_quantity: number;
    status: string;
    is_simulated: boolean;
  }>;
  insights: string[];
}

export interface ModelBenchmarkItem {
  module: string;
  dataset: string;
  scope: string;
  best_model: string;
  status: 'evaluated' | 'awaiting_training';
  primary_metric_name: string;
  primary_metric_value: number | null;
  secondary_metric_name: string;
  secondary_metric_value: number | null;
  evaluated_at: string | null;
  note: string;
}

export interface ModelPerformanceResponse {
  total_benchmarks: number;
  evaluated_count: number;
  note: string;
  models: ModelBenchmarkItem[];
}
