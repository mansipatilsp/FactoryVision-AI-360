export interface HealthResponse {
  status: 'ok';
  service: string;
  version: string;
  phase: number;
  environment: string;
  timestamp: string;
}

export interface HardwareSnapshot {
  os_name: string;
  os_release: string;
  architecture: string;
  python_version: string;
  cpu_cores_logical: number;
  ram_total_gb: number;
  ram_available_gb: number;
  ram_used_percent: number;
  disk_total_gb: number;
  disk_free_gb: number;
  low_ram_mode: boolean;
  max_image_size: number;
}

export interface ModuleReadiness {
  id: number;
  key: string;
  name: string;
  target_phase: number;
  status: 'active' | 'planned';
  dataset_dir: string;
  primary_data_sources: string;
  data_disclaimer: string;
}

export interface DatasetDirectoryStatus {
  name: string;
  path: string;
  exists: boolean;
  file_count: number;
}

export interface SystemStatusResponse {
  service: string;
  version: string;
  current_phase: number;
  timestamp: string;
  database_status: 'not_configured_phase_5';
  ml_inference_status: 'not_loaded_phase_2_to_4';
  hardware: HardwareSnapshot;
  modules: ModuleReadiness[];
  datasets: DatasetDirectoryStatus[];
}
