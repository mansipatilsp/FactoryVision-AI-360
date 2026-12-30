import { useCallback, useEffect, useState } from 'react';
import axios from 'axios';
import {
  AlertTriangle,
  BarChart3,
  Download,
  Lightbulb,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { StatusBadge } from '../components/StatusBadge';
import {
  fetchExportReport,
  fetchProductionAnalytics,
  fetchProductionOverview,
} from '../services/api';
import type { ProductionAnalytics, ProductionOverview } from '../types/production';

export function ProductionDashboardPage() {
  const [overview, setOverview] = useState<ProductionOverview | null>(null);
  const [analytics, setAnalytics] = useState<ProductionAnalytics | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [ov, an] = await Promise.all([
        fetchProductionOverview(),
        fetchProductionAnalytics(),
      ]);
      setOverview(ov);
      setAnalytics(an);
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Failed to load analytics.');
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleExport = async () => {
    const data = await fetchExportReport();
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `factoryvision_report_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const m = overview?.metrics;

  return (
    <div className="space-y-6">
      <section className="flex flex-col justify-between gap-4 border-b border-slate-800/80 pb-5 md:flex-row md:items-end">
        <div>
          <span className="font-mono text-xs text-cyan-400">MODULE 06 · PHASE 6</span>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            Production Intelligence Dashboard
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-400">
            Centralized manufacturing KPIs, daily trends, machine downtime, and exportable reports
            queried from SQLAlchemy ({overview?.database_backend ?? 'db'}).
          </p>
        </div>
        <div className="flex items-center gap-3">
          <StatusBadge variant="amber">Seeded Demo Data (Simulated)</StatusBadge>
          <button
            id="btn-export-report"
            type="button"
            onClick={() => void handleExport()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
          >
            <Download className="h-3.5 w-3.5" />
            Export JSON Report
          </button>
        </div>
      </section>

      {error && (
        <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      {/* KPI Row */}
      <section className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="surface-panel card-3d p-4">
          <p className="text-xs text-slate-400">Total Produced (Sim)</p>
          <p className="mt-2 font-mono text-2xl font-semibold text-white">{m?.total_produced ?? '—'}</p>
          <p className="mt-1 text-xs text-slate-500">{m?.total_inspected ?? 0} inspected</p>
        </div>
        <div className="surface-panel card-3d p-4">
          <p className="text-xs text-slate-400">Quality Pass Rate</p>
          <p className="mt-2 font-mono text-2xl font-semibold text-emerald-300">
            {m ? `${m.quality_pass_rate_percent.toFixed(1)}%` : '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500">{m?.total_defective ?? 0} defective ({m?.defect_percentage ?? 0}%)</p>
        </div>
        <div className="surface-panel card-3d p-4">
          <p className="text-xs text-slate-400">Active Machines</p>
          <p className="mt-2 font-mono text-2xl font-semibold text-cyan-300">{m?.active_machines ?? '—'}</p>
          <p className="mt-1 text-xs text-slate-500">{m?.total_downtime_minutes ?? 0} min downtime</p>
        </div>
        <div className="surface-panel card-3d p-4">
          <p className="text-xs text-slate-400">Critical Alerts</p>
          <p className="mt-2 font-mono text-2xl font-semibold text-amber-300">{m?.open_critical_alerts ?? '—'}</p>
          <p className="mt-1 text-xs text-slate-500">Wastage est: {m?.estimated_wastage_units ?? 0} units</p>
        </div>
      </section>

      {/* Recharts Visualizations */}
      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="surface-panel p-5">
          <div className="flex items-center gap-2 mb-4">
            <BarChart3 className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Daily Production &amp; Defects (Simulated)
            </h2>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.daily_trends ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="produced" name="Produced" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                <Bar dataKey="defective" name="Defective" fill="#f43f5e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="surface-panel p-5">
          <div className="flex items-center gap-2 mb-4">
            <AlertTriangle className="h-4 w-4 text-amber-400" />
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Machine Downtime (Minutes)
            </h2>
          </div>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.machine_breakdown ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="machine_code" stroke="#94a3b8" fontSize={12} />
                <YAxis stroke="#94a3b8" fontSize={12} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                <Bar dataKey="downtime_minutes" name="Downtime (min)" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      {/* Decision Support Insights */}
      <section className="surface-panel p-5 space-y-3">
        <div className="flex items-center gap-2">
          <Lightbulb className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Decision-Support Insights
          </h2>
        </div>
        <ul className="space-y-2 text-xs text-slate-300">
          {(analytics?.insights ?? []).map((tip, idx) => (
            <li key={idx} className="rounded-lg border border-slate-800 bg-obsidian px-3 py-2">
              {tip}
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}
