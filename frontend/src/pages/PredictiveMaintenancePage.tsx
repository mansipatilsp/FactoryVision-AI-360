import { useCallback, useEffect, useState } from 'react';
import axios from 'axios';
import { Activity, AlertTriangle, Bell, Cpu, Loader2 } from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import {
  fetchLatestSensors,
  fetchMaintenanceAlerts,
  fetchMaintenanceModelInfo,
  predictMaintenance,
  triggerSensorTick,
} from '../services/api';
import type {
  MLModelInfo,
  MaintenanceAlert,
  MaintenancePredictionResult,
  SensorReading,
} from '../types/ml';

export function PredictiveMaintenancePage() {
  const [modelInfo, setModelInfo] = useState<MLModelInfo | null>(null);
  const [sensors, setSensors] = useState<SensorReading[]>([]);
  const [alerts, setAlerts] = useState<MaintenanceAlert[]>([]);
  const [prediction, setPrediction] = useState<MaintenancePredictionResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [machineId, setMachineId] = useState('MCH-CNC-01');
  const [machineType, setMachineType] = useState<'L' | 'M' | 'H'>('M');
  const [airTemp, setAirTemp] = useState(300.0);
  const [procTemp, setProcTemp] = useState(310.0);
  const [rpm, setRpm] = useState(1500);
  const [torque, setTorque] = useState(40.0);
  const [toolWear, setToolWear] = useState(80);

  const loadAll = useCallback(async () => {
    try {
      const [info, sens, al] = await Promise.all([
        fetchMaintenanceModelInfo(),
        fetchLatestSensors(),
        fetchMaintenanceAlerts(),
      ]);
      setModelInfo(info);
      setSensors(sens.latest);
      setAlerts(al.alerts);
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Failed to load maintenance data.');
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handlePredict = async (isSimulatedInput = false) => {
    setBusy(true);
    setError(null);
    try {
      const res = await predictMaintenance({
        machine_id: machineId,
        machine_type: machineType,
        air_temperature_k: airTemp,
        process_temperature_k: procTemp,
        rotational_speed_rpm: rpm,
        torque_nm: torque,
        tool_wear_min: toolWear,
        is_simulated_input: isSimulatedInput,
      });
      setPrediction(res);
      await loadAll();
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Prediction failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleSimulateTick = async (stress: boolean) => {
    setBusy(true);
    setError(null);
    try {
      const { readings } = await triggerSensorTick(stress);
      setSensors(readings);
      if (readings.length > 0) {
        const first = readings[0];
        setMachineId(first.machine_id);
        setMachineType(first.machine_type);
        setAirTemp(first.air_temperature_k);
        setProcTemp(first.process_temperature_k);
        setRpm(first.rotational_speed_rpm);
        setTorque(first.torque_nm);
        setToolWear(first.tool_wear_min);
      }
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Simulation failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <section className="flex flex-col justify-between gap-4 border-b border-slate-800/80 pb-5 md:flex-row md:items-end">
        <div>
          <span className="font-mono text-xs text-cyan-400">MODULE 05 · PHASE 4</span>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            Predictive Maintenance &amp; Sensor Monitor
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-400">
            Trained on AI4I 2020 (UCI #601). Pairs live failure-risk inference with clearly labeled
            simulated sensor readings for testing alerts and dashboards.
          </p>
        </div>
        {modelInfo && (
          <StatusBadge variant={modelInfo.ready ? 'emerald' : 'amber'}>
            {modelInfo.ready ? `Ready: ${modelInfo.best_model}` : 'Model Not Trained'}
          </StatusBadge>
        )}
      </section>

      {error && (
        <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* Simulated Sensor Fleet */}
      <section className="surface-panel space-y-4 p-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Industrial Sensor Simulator (SIMULATED DATA)
            </h2>
          </div>
          <div className="flex gap-2">
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleSimulateTick(false)}
              className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20 disabled:opacity-50"
            >
              Generate Normal Tick
            </button>
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleSimulateTick(true)}
              className="rounded-lg border border-rose-500/40 bg-rose-950/30 px-3 py-1.5 text-xs font-medium text-rose-200 hover:bg-rose-950/50 disabled:opacity-50"
            >
              Simulate High-Stress Tick
            </button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
          {sensors.length === 0 ? (
            <p className="text-xs text-slate-500 col-span-full">
              Click a simulate button above to generate clearly labeled synthetic readings for the 3 demo machines.
            </p>
          ) : (
            sensors.map((s) => (
              <div key={s.machine_id} className="surface-subtle p-3.5 text-xs space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold text-white">{s.machine_id}</span>
                  <StatusBadge variant="amber">SIMULATED</StatusBadge>
                </div>
                <p className="text-slate-400">{s.machine_name}</p>
                <div className="grid grid-cols-2 gap-1 pt-1 font-mono text-[11px] text-slate-300">
                  <span>Temp: {s.air_temperature_k} / {s.process_temperature_k} K</span>
                  <span>RPM: {s.rotational_speed_rpm}</span>
                  <span>Torque: {s.torque_nm} Nm</span>
                  <span>Wear: {s.tool_wear_min} min</span>
                  <span>Vib: {s.vibration_mm_s} mm/s</span>
                  <span>Load: {s.machine_load_pct}%</span>
                </div>
              </div>
            ))
          )}
        </div>
      </section>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Input Form */}
        <section className="surface-panel space-y-4 p-5 lg:col-span-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Predict Machine Failure Risk
          </h2>
          <div className="grid grid-cols-2 gap-3 text-xs">
            <label className="space-y-1">
              <span className="text-slate-400">Machine ID</span>
              <input value={machineId} onChange={(e) => setMachineId(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-obsidian px-2.5 py-2 font-mono text-slate-200" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Quality Type</span>
              <select value={machineType} onChange={(e) => setMachineType(e.target.value as 'L' | 'M' | 'H')} className="w-full rounded-lg border border-slate-700 bg-obsidian px-2.5 py-2 text-slate-200">
                <option value="L">L (Low)</option>
                <option value="M">M (Medium)</option>
                <option value="H">H (High)</option>
              </select>
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Air Temp (K)</span>
              <input type="number" step="0.1" value={airTemp} onChange={(e) => setAirTemp(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-obsidian px-2.5 py-2 font-mono text-slate-200" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Process Temp (K)</span>
              <input type="number" step="0.1" value={procTemp} onChange={(e) => setProcTemp(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-obsidian px-2.5 py-2 font-mono text-slate-200" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Speed (RPM)</span>
              <input type="number" value={rpm} onChange={(e) => setRpm(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-obsidian px-2.5 py-2 font-mono text-slate-200" />
            </label>
            <label className="space-y-1">
              <span className="text-slate-400">Torque (Nm)</span>
              <input type="number" step="0.1" value={torque} onChange={(e) => setTorque(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-obsidian px-2.5 py-2 font-mono text-slate-200" />
            </label>
            <label className="col-span-2 space-y-1">
              <span className="text-slate-400">Tool Wear (min)</span>
              <input type="number" value={toolWear} onChange={(e) => setToolWear(Number(e.target.value))} className="w-full rounded-lg border border-slate-700 bg-obsidian px-2.5 py-2 font-mono text-slate-200" />
            </label>
          </div>
          <button
            id="btn-predict-maintenance"
            type="button"
            disabled={busy}
            onClick={() => void handlePredict(true)}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-obsidian hover:bg-cyan-400 disabled:opacity-50"
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Cpu className="h-4 w-4" />}
            Run Failure-Risk Prediction
          </button>
        </section>

        {/* Result & Model Comparison */}
        <section className="surface-panel space-y-4 p-5 lg:col-span-7">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Prediction Output &amp; AI4I 2020 Model Comparison
          </h2>

          {prediction && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-obsidian p-4">
              <div>
                <p className="text-xs text-slate-400">{prediction.machine_id} · {prediction.model_used}</p>
                <p className="mt-1 font-mono text-2xl font-semibold text-white">
                  {prediction.failure_risk_percent.toFixed(1)}% failure risk
                </p>
              </div>
              <StatusBadge
                variant={
                  prediction.health_status === 'Healthy'
                    ? 'emerald'
                    : prediction.health_status === 'Warning'
                      ? 'amber'
                      : 'rose'
                }
              >
                {prediction.health_status}
              </StatusBadge>
            </div>
          )}

          {modelInfo && modelInfo.comparison.length > 0 ? (
            <div className="overflow-x-auto rounded-lg border border-slate-800">
              <table className="w-full text-left text-xs">
                <thead className="bg-navy-900 text-slate-400">
                  <tr>
                    <th className="px-3 py-2 font-medium">Model</th>
                    <th className="px-3 py-2 font-medium">Precision</th>
                    <th className="px-3 py-2 font-medium">Recall</th>
                    <th className="px-3 py-2 font-medium">F1</th>
                    <th className="px-3 py-2 font-medium">ROC-AUC</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70 font-mono text-slate-200">
                  {modelInfo.comparison.map((row) => (
                    <tr key={row.model}>
                      <td className="px-3 py-2 font-sans">{row.model}</td>
                      <td className="px-3 py-2">{row.precision.toFixed(3)}</td>
                      <td className="px-3 py-2">{row.recall.toFixed(3)}</td>
                      <td className="px-3 py-2 text-cyan-300">{row.f1_score.toFixed(3)}</td>
                      <td className="px-3 py-2">{row.roc_auc.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-xs text-slate-500">
              Run <code className="font-mono">download_ml_datasets.py --dataset ai4i</code> and{' '}
              <code className="font-mono">train_maintenance.py</code> to record real model comparison metrics.
            </p>
          )}
        </section>
      </div>

      {/* Alerts */}
      <section className="surface-panel p-5">
        <div className="flex items-center gap-2">
          <Bell className="h-4 w-4 text-amber-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Maintenance Alerts ({alerts.length})
          </h2>
        </div>
        {alerts.length === 0 ? (
          <p className="mt-3 text-xs text-slate-500">No Warning or Critical alerts triggered yet.</p>
        ) : (
          <ul className="mt-3 space-y-2 text-xs">
            {alerts.slice(0, 8).map((a) => (
              <li key={a.alert_id} className="flex items-center justify-between gap-3 rounded-lg border border-slate-800 bg-obsidian px-3 py-2">
                <div className="flex items-center gap-2">
                  <AlertTriangle className={`h-4 w-4 ${a.severity === 'Critical' ? 'text-rose-400' : 'text-amber-400'}`} />
                  <span className="text-slate-200">{a.message}</span>
                </div>
                {a.is_simulated && <StatusBadge variant="amber">SIM</StatusBadge>}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
