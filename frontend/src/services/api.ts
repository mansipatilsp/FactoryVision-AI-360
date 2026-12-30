import axios from 'axios';
import type {
  AssemblyConfig,
  AssemblyHistoryResponse,
  AssemblyInspectionRecord,
} from '../types/assembly';
import type {
  ComponentDetectionResult,
  ComponentHistoryResponse,
  ComponentModelInfo,
} from '../types/components';
import type {
  DefectHistoryResponse,
  DefectInspectionRecord,
  DefectModelInfo,
} from '../types/defects';
import type {
  MLModelInfo,
  MaintenanceAlert,
  MaintenancePredictionResult,
  QualityPredictionResult,
  SensorReading,
} from '../types/ml';
import type { HealthResponse, SystemStatusResponse } from '../types/system';

export const apiOrigin = import.meta.env.VITE_API_BASE_URL
  ? import.meta.env.VITE_API_BASE_URL.replace(/\/$/, '')
  : '';

const baseURL = apiOrigin ? `${apiOrigin}/api` : '/api';

export const apiClient = axios.create({
  baseURL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('fv_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export function resolveApiAssetUrl(path: string | null): string | null {
  if (!path) return null;
  return apiOrigin ? `${apiOrigin}${path}` : path;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health');
  return data;
}

export async function fetchSystemStatus(): Promise<SystemStatusResponse> {
  const { data } = await apiClient.get<SystemStatusResponse>('/system/status');
  return data;
}

// Module 1: Component Recognition
export async function fetchComponentModelInfo(): Promise<ComponentModelInfo> {
  const { data } = await apiClient.get<ComponentModelInfo>('/components/model-info');
  return data;
}

export async function fetchComponentHistory(limit = 20): Promise<ComponentHistoryResponse> {
  const { data } = await apiClient.get<ComponentHistoryResponse>('/components/results', { params: { limit } });
  return data;
}

export async function detectComponents(params: {
  file: Blob;
  filename: string;
  source: 'upload' | 'webcam';
  confidence: number;
  expectedCountsJson?: string;
}): Promise<ComponentDetectionResult> {
  const form = new FormData();
  form.append('file', params.file, params.filename);
  form.append('source', params.source);
  form.append('confidence', String(params.confidence));
  if (params.expectedCountsJson && params.expectedCountsJson.trim()) {
    form.append('expected_counts_json', params.expectedCountsJson.trim());
  }
  const { data } = await apiClient.post<ComponentDetectionResult>('/components/detect', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

// Module 2: Assembly Verification
export async function fetchAssemblyConfigs(): Promise<AssemblyConfig[]> {
  const { data } = await apiClient.get<AssemblyConfig[]>('/assembly/configs');
  return data;
}

export async function createAssemblyConfig(payload: {
  name: string;
  description: string;
  expected_components: Record<string, number>;
  allow_unexpected: boolean;
}): Promise<AssemblyConfig> {
  const { data } = await apiClient.post<AssemblyConfig>('/assembly/configs', payload);
  return data;
}

export async function deleteAssemblyConfig(configId: string): Promise<void> {
  await apiClient.delete(`/assembly/configs/${configId}`);
}

export async function verifyAssembly(payload: {
  product_id: string;
  config_id?: string;
  expected_components?: Record<string, number>;
  allow_unexpected?: boolean;
  detected_counts: Record<string, number>;
  inspector_notes?: string;
}): Promise<AssemblyInspectionRecord> {
  const { data } = await apiClient.post<AssemblyInspectionRecord>('/assembly/verify', payload);
  return data;
}

export async function fetchAssemblyHistory(limit = 20): Promise<AssemblyHistoryResponse> {
  const { data } = await apiClient.get<AssemblyHistoryResponse>('/assembly/history', { params: { limit } });
  return data;
}

// Module 3: Visual Defect Detection
export async function fetchDefectModelInfo(): Promise<DefectModelInfo> {
  const { data } = await apiClient.get<DefectModelInfo>('/defects/model-info');
  return data;
}

export async function detectDefects(params: {
  file: Blob;
  filename: string;
  source: 'upload' | 'webcam';
  confidence: number;
}): Promise<DefectInspectionRecord> {
  const form = new FormData();
  form.append('file', params.file, params.filename);
  form.append('source', params.source);
  form.append('confidence', String(params.confidence));
  const { data } = await apiClient.post<DefectInspectionRecord>('/defects/detect', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function fetchDefectHistory(limit = 20): Promise<DefectHistoryResponse> {
  const { data } = await apiClient.get<DefectHistoryResponse>('/defects/history', { params: { limit } });
  return data;
}

// Module 4: Predictive Quality
export async function fetchQualityModelInfo(): Promise<MLModelInfo> {
  const { data } = await apiClient.get<MLModelInfo>('/predictions/quality/model-info');
  return data;
}

export async function predictQuality(payload: {
  product_id: string;
  sensor_values: Record<string, number | null>;
}): Promise<QualityPredictionResult> {
  const { data } = await apiClient.post<QualityPredictionResult>('/predictions/quality', payload);
  return data;
}

// Module 5: Predictive Maintenance & Synthetic Sensors
export async function fetchMaintenanceModelInfo(): Promise<MLModelInfo> {
  const { data } = await apiClient.get<MLModelInfo>('/maintenance/model-info');
  return data;
}

export async function predictMaintenance(payload: {
  machine_id: string;
  machine_type: 'L' | 'M' | 'H';
  air_temperature_k: number;
  process_temperature_k: number;
  rotational_speed_rpm: number;
  torque_nm: number;
  tool_wear_min: number;
  is_simulated_input: boolean;
}): Promise<MaintenancePredictionResult> {
  const { data } = await apiClient.post<MaintenancePredictionResult>('/maintenance/predict', payload);
  return data;
}

export async function fetchMaintenanceAlerts(): Promise<{ total: number; alerts: MaintenanceAlert[] }> {
  const { data } = await apiClient.get<{ total: number; alerts: MaintenanceAlert[] }>('/maintenance/alerts');
  return data;
}

export async function triggerSensorTick(stress = false): Promise<{ readings: SensorReading[] }> {
  const { data } = await apiClient.post<{ readings: SensorReading[] }>('/sensors/simulate-tick', null, {
    params: { stress },
  });
  return data;
}

export async function fetchLatestSensors(): Promise<{ latest: SensorReading[] }> {
  const { data } = await apiClient.get<{ latest: SensorReading[] }>('/sensors/latest');
  return data;
}

// Module 6: Production Intelligence, Real Model Benchmarks & Reports
export async function fetchProductionOverview() {
  const { data } = await apiClient.get('/production/overview');
  return data;
}

export async function fetchProductionAnalytics() {
  const { data } = await apiClient.get('/production/analytics');
  return data;
}

export async function fetchModelBenchmarks() {
  const { data } = await apiClient.get('/production/models');
  return data;
}

export async function fetchExportReport() {
  const { data } = await apiClient.get('/production/reports');
  return data;
}

// Phase 7: Authentication & RBAC
export async function registerUser(payload: { email: string; full_name: string; password: string }) {
  const { data } = await apiClient.post('/auth/register', payload);
  return data;
}

export async function loginUser(payload: { email: string; password: string }) {
  const { data } = await apiClient.post('/auth/login', payload);
  return data;
}

export async function fetchMe() {
  const { data } = await apiClient.get('/auth/me');
  return data;
}
