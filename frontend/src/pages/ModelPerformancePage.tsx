import { useEffect, useState } from 'react';
import axios from 'axios';
import { Award } from 'lucide-react';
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
import { fetchModelBenchmarks } from '../services/api';
import type { ModelPerformanceResponse } from '../types/production';

export function ModelPerformancePage() {
  const [data, setData] = useState<ModelPerformanceResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchModelBenchmarks()
      .then(setData)
      .catch((err) =>
        setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Failed to load benchmarks.')
      );
  }, []);

  const chartData = (data?.models ?? [])
    .filter((m) => m.status === 'evaluated' && m.primary_metric_value !== null)
    .map((m) => ({
      name: m.dataset.split(' (')[0],
      primary: m.primary_metric_value,
      secondary: m.secondary_metric_value ?? 0,
    }));

  return (
    <div className="space-y-6">
      <section className="flex flex-col justify-between gap-4 border-b border-slate-800/80 pb-5 md:flex-row md:items-end">
        <div>
          <span className="font-mono text-xs text-cyan-400">REAL BENCHMARK REGISTRY</span>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            Model Performance Dashboard
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-400">
            Reads verified JSON evaluation reports directly from <code className="font-mono text-cyan-300">docs/reports/</code>.
            Zero fabricated metrics.
          </p>
        </div>
        {data && (
          <StatusBadge variant="emerald">
            {data.evaluated_count} / {data.total_benchmarks} Real Benchmarks Evaluated
          </StatusBadge>
        )}
      </section>

      {error && (
        <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      {chartData.length > 0 && (
        <section className="surface-panel p-5">
          <div className="flex items-center gap-2 mb-4">
            <Award className="h-4 w-4 text-cyan-400" />
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Cross-Dataset Score Comparison (F1 / Macro-F1 vs. ROC-AUC / Accuracy)
            </h2>
          </div>
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                <YAxis domain={[0, 1]} stroke="#94a3b8" fontSize={12} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 12 }} />
                <Bar dataKey="primary" name="Primary (F1 / Macro-F1)" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                <Bar dataKey="secondary" name="Secondary (AUC / Acc)" fill="#3b82f6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>
      )}

      <section className="surface-panel overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-800 bg-navy-900 text-slate-400">
            <tr>
              <th className="px-4 py-3 font-medium">Module</th>
              <th className="px-4 py-3 font-medium">Dataset &amp; Scope</th>
              <th className="px-4 py-3 font-medium">Best Model</th>
              <th className="px-4 py-3 font-medium">Primary</th>
              <th className="px-4 py-3 font-medium">Secondary</th>
              <th className="px-4 py-3 font-medium">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70">
            {(data?.models ?? []).map((m) => (
              <tr key={`${m.module}-${m.dataset}`} className="align-top">
                <td className="px-4 py-3 font-medium text-white">{m.module}</td>
                <td className="px-4 py-3">
                  <p className="text-slate-200">{m.dataset}</p>
                  <p className="mt-0.5 text-[11px] text-amber-200/80">{m.scope}</p>
                  <p className="mt-0.5 text-[11px] text-slate-500">{m.note}</p>
                </td>
                <td className="px-4 py-3 text-slate-300">{m.best_model}</td>
                <td className="px-4 py-3 font-mono text-cyan-300">
                  {m.primary_metric_value !== null ? `${m.primary_metric_name}: ${m.primary_metric_value.toFixed(4)}` : '—'}
                </td>
                <td className="px-4 py-3 font-mono text-blue-300">
                  {m.secondary_metric_value !== null ? `${m.secondary_metric_name}: ${m.secondary_metric_value.toFixed(4)}` : '—'}
                </td>
                <td className="px-4 py-3">
                  <StatusBadge variant={m.status === 'evaluated' ? 'emerald' : 'amber'}>
                    {m.status === 'evaluated' ? 'Evaluated' : 'Awaiting Data'}
                  </StatusBadge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
