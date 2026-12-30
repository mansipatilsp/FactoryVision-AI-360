import { useCallback, useEffect, useState } from 'react';
import axios from 'axios';
import { AlertTriangle, Loader2, ShieldCheck } from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import { fetchQualityModelInfo, predictQuality } from '../services/api';
import type { MLModelInfo, QualityPredictionResult } from '../types/ml';

export function PredictiveQualityPage() {
  const [modelInfo, setModelInfo] = useState<MLModelInfo | null>(null);
  const [productId, setProductId] = useState('PROD-Q-101');
  const [sensorJson, setSensorJson] = useState('{}');
  const [result, setResult] = useState<QualityPredictionResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadInfo = useCallback(async () => {
    try {
      const info = await fetchQualityModelInfo();
      setModelInfo(info);
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Failed to load SECOM model info.');
    }
  }, []);

  useEffect(() => {
    void loadInfo();
  }, [loadInfo]);

  const handlePredict = async () => {
    setError(null);
    let parsed: Record<string, number | null>;
    try {
      parsed = JSON.parse(sensorJson || '{}');
    } catch {
      setError('Sensor values must be valid JSON (e.g. {"sensor_59": 1.4}).');
      return;
    }

    setBusy(true);
    try {
      const res = await predictQuality({ product_id: productId, sensor_values: parsed });
      setResult(res);
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Quality prediction failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <section className="flex flex-col justify-between gap-4 border-b border-slate-800/80 pb-5 md:flex-row md:items-end">
        <div>
          <span className="font-mono text-xs text-cyan-400">MODULE 04 · PHASE 4</span>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            Predictive Quality Analytics
          </h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-400">
            Transferable industrial quality-risk prediction trained on the SECOM dataset (UCI #179)
            with anti-leakage imputation, variance/feature selection, and class-imbalance handling.
          </p>
        </div>
        {modelInfo && (
          <StatusBadge variant={modelInfo.ready ? 'emerald' : 'amber'}>
            {modelInfo.ready ? `Ready: ${modelInfo.best_model}` : 'Model Not Trained'}
          </StatusBadge>
        )}
      </section>

      {/* Mandatory SECOM Semiconductor Disclaimer */}
      <div className="rounded-xl border border-amber-500/35 bg-amber-950/20 p-4 text-xs leading-relaxed text-amber-100">
        <div className="flex items-start gap-2.5">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
          <p>
            <strong>Benchmark Disclaimer:</strong> SECOM is a{' '}
            <strong>semiconductor manufacturing dataset</strong> used as a transferable industrial
            quality-prediction benchmark — <strong>not</strong> automobile-specific training data.
          </p>
        </div>
      </div>

      {error && (
        <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <section className="surface-panel space-y-4 p-5 lg:col-span-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Run Quality-Risk Prediction
          </h2>
          <label className="block space-y-1 text-xs">
            <span className="text-slate-400">Product / Batch Identifier</span>
            <input value={productId} onChange={(e) => setProductId(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 font-mono text-slate-200" />
          </label>
          <label className="block space-y-1 text-xs">
            <span className="text-slate-400">
              Sensor Measurements JSON (unspecified sensors use training medians)
            </span>
            <textarea rows={4} value={sensorJson} onChange={(e) => setSensorJson(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 font-mono text-slate-200" />
          </label>
          {modelInfo?.top_input_sensors && modelInfo.top_input_sensors.length > 0 && (
            <p className="text-[11px] font-mono text-slate-400">
              Top influential sensors: {modelInfo.top_input_sensors.slice(0, 6).join(', ')}
            </p>
          )}
          <button
            id="btn-predict-quality"
            type="button"
            disabled={busy}
            onClick={() => void handlePredict()}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-obsidian hover:bg-cyan-400 disabled:opacity-50"
          >
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            Predict Quality Risk
          </button>
        </section>

        <section className="surface-panel space-y-4 p-5 lg:col-span-7">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Prediction &amp; SECOM Model Comparison
          </h2>

          {result && (
            <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-obsidian p-4">
              <div>
                <p className="text-xs text-slate-400">
                  {result.product_id} · {result.model_used} ({result.provided_sensors}/{result.total_model_sensors} sensors provided)
                </p>
                <p className="mt-1 font-mono text-2xl font-semibold text-white">
                  {result.quality_risk_percent.toFixed(1)}% fail risk ({result.predicted_outcome})
                </p>
              </div>
              <StatusBadge
                variant={
                  result.risk_category === 'Low Risk'
                    ? 'emerald'
                    : result.risk_category === 'Medium Risk'
                      ? 'amber'
                      : 'rose'
                }
              >
                {result.risk_category}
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
                      <td className="px-3 py-2">{row.f1_score.toFixed(3)}</td>
                      <td className="px-3 py-2 text-cyan-300">{row.roc_auc.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="text-xs text-slate-500">
              Train SECOM models via <code className="font-mono">download_ml_datasets.py --dataset secom</code> and{' '}
              <code className="font-mono">train_quality.py</code> to record real metrics.
            </p>
          )}

          {modelInfo && modelInfo.feature_importance.length > 0 && (
            <div className="space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Top Influential Features (Explainable AI)
              </h3>
              <div className="space-y-1.5">
                {modelInfo.feature_importance.slice(0, 6).map((f) => (
                  <div key={f.feature} className="flex items-center gap-3 text-xs font-mono">
                    <span className="w-24 text-slate-300">{f.feature}</span>
                    <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full bg-cyan-400"
                        style={{ width: `${Math.min(100, f.importance * 350)}%` }}
                      />
                    </div>
                    <span className="w-12 text-right text-slate-400">{(f.importance * 100).toFixed(1)}%</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
