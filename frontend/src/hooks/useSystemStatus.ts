import { useCallback, useEffect, useState } from 'react';
import { fetchHealth, fetchSystemStatus } from '../services/api';
import type { HealthResponse, SystemStatusResponse } from '../types/system';

interface SystemStatusState {
  health: HealthResponse | null;
  status: SystemStatusResponse | null;
  loading: boolean;
  error: string | null;
  lastChecked: string | null;
  refresh: () => Promise<void>;
}

export function useSystemStatus(): SystemStatusState {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [status, setStatus] = useState<SystemStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastChecked, setLastChecked] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [healthData, statusData] = await Promise.all([
        fetchHealth(),
        fetchSystemStatus(),
      ]);
      setHealth(healthData);
      setStatus(statusData);
      setLastChecked(new Date().toLocaleTimeString());
    } catch (err) {
      const message =
        err instanceof Error
          ? err.message
          : 'Unable to reach FastAPI backend on port 8000.';
      setHealth(null);
      setStatus(null);
      setError(
        `Backend unreachable (${message}). Start FastAPI with: uvicorn app.main:app --reload`
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { health, status, loading, error, lastChecked, refresh };
}
