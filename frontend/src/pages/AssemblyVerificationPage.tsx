import { useCallback, useEffect, useState } from 'react';
import axios from 'axios';
import {
  CheckCircle2,
  ClipboardCheck,
  History,
  Plus,
  Trash2,
  XCircle,
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import {
  createAssemblyConfig,
  deleteAssemblyConfig,
  fetchAssemblyConfigs,
  fetchAssemblyHistory,
  verifyAssembly,
} from '../services/api';
import type {
  AssemblyConfig,
  AssemblyInspectionRecord,
} from '../types/assembly';

export function AssemblyVerificationPage() {
  const [configs, setConfigs] = useState<AssemblyConfig[]>([]);
  const [history, setHistory] = useState<AssemblyInspectionRecord[]>([]);
  const [selectedConfigId, setSelectedConfigId] = useState<string>('');
  const [productId, setProductId] = useState('VEH-ASM-001');
  const [detectedJson, setDetectedJson] = useState('{"bolt": 4, "nut": 3, "washer": 4}');
  const [notes, setNotes] = useState('');
  const [result, setResult] = useState<AssemblyInspectionRecord | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Admin rule creation state
  const [newName, setNewName] = useState('');
  const [newExpectedJson, setNewExpectedJson] = useState('{"bolt": 4, "nut": 4}');
  const [newAllowUnexpected, setNewAllowUnexpected] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const [cfgs, hist] = await Promise.all([
        fetchAssemblyConfigs(),
        fetchAssemblyHistory(20),
      ]);
      setConfigs(cfgs);
      setHistory(hist.results);
      if (!selectedConfigId && cfgs.length > 0) {
        setSelectedConfigId(cfgs[0].config_id);
      }
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Failed to load assembly rules.');
    }
  }, [selectedConfigId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleVerify = async () => {
    setError(null);
    let parsedCounts: Record<string, number>;
    try {
      const raw = JSON.parse(detectedJson);
      if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
        throw new Error('Detected counts must be a JSON object.');
      }
      parsedCounts = raw as Record<string, number>;
    } catch (e) {
      setError(`Invalid detected counts JSON: ${e instanceof Error ? e.message : 'parse error'}`);
      return;
    }

    setBusy(true);
    try {
      const record = await verifyAssembly({
        product_id: productId.trim() || 'PROD-001',
        config_id: selectedConfigId || undefined,
        detected_counts: parsedCounts,
        inspector_notes: notes,
      });
      setResult(record);
      await loadData();
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Verification failed.');
    } finally {
      setBusy(false);
    }
  };

  const handleCreateConfig = async () => {
    setError(null);
    try {
      const expected = JSON.parse(newExpectedJson);
      const created = await createAssemblyConfig({
        name: newName.trim(),
        description: 'Custom administrator assembly rule.',
        expected_components: expected,
        allow_unexpected: newAllowUnexpected,
      });
      setNewName('');
      setSelectedConfigId(created.config_id);
      await loadData();
    } catch (err) {
      setError(
        axios.isAxiosError(err)
          ? (err.response?.data?.detail ?? err.message)
          : `Invalid rule input: ${err instanceof Error ? err.message : 'error'}`
      );
    }
  };

  const handleDeleteConfig = async (configId: string) => {
    try {
      await deleteAssemblyConfig(configId);
      if (selectedConfigId === configId) setSelectedConfigId('');
      await loadData();
    } catch (err) {
      setError(axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Delete failed.');
    }
  };

  const selectedCfg = configs.find((c) => c.config_id === selectedConfigId);

  return (
    <div className="space-y-6">
      <section className="border-b border-slate-800/80 pb-5">
        <span className="font-mono text-xs text-cyan-400">MODULE 02 · PHASE 3</span>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white sm:text-3xl">
          Intelligent Assembly Verification
        </h1>
        <p className="mt-1 max-w-2xl text-sm text-slate-400">
          Compare detected component counts against configurable expected assembly rules to catch
          missing parts, excess quantities, and unexpected components with PASS/FAIL reports.
        </p>
      </section>

      {error && (
        <div role="alert" className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200">
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Verify Form */}
        <section className="surface-panel space-y-4 p-5 lg:col-span-6">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Run Assembly Verification
          </h2>

          <div>
            <label htmlFor="asm-config" className="block text-xs font-medium text-slate-300">
              Expected Assembly Configuration
            </label>
            <select
              id="asm-config"
              value={selectedConfigId}
              onChange={(e) => setSelectedConfigId(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 text-xs text-slate-100 focus:border-cyan-500 focus:outline-none"
            >
              {configs.map((cfg) => (
                <option key={cfg.config_id} value={cfg.config_id}>
                  {cfg.name}
                </option>
              ))}
            </select>
            {selectedCfg && (
              <p className="mt-1.5 font-mono text-[11px] text-cyan-300">
                Required: {JSON.stringify(selectedCfg.expected_components)} · allow_unexpected={String(selectedCfg.allow_unexpected)}
              </p>
            )}
          </div>

          <div>
            <label htmlFor="asm-product-id" className="block text-xs font-medium text-slate-300">
              Product / Unit Identifier
            </label>
            <input
              id="asm-product-id"
              type="text"
              value={productId}
              onChange={(e) => setProductId(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 font-mono text-xs text-slate-200 focus:border-cyan-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="asm-detected" className="block text-xs font-medium text-slate-300">
              Detected Component Counts (from Module 1 YOLO or manual test)
            </label>
            <textarea
              id="asm-detected"
              rows={3}
              value={detectedJson}
              onChange={(e) => setDetectedJson(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 font-mono text-xs text-slate-200 focus:border-cyan-500 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="asm-notes" className="block text-xs font-medium text-slate-300">
              Inspector Notes (optional)
            </label>
            <input
              id="asm-notes"
              type="text"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Shift A bench check"
              className="mt-1.5 w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 text-xs text-slate-200 focus:border-cyan-500 focus:outline-none"
            />
          </div>

          <button
            id="btn-verify-assembly"
            type="button"
            disabled={busy || !selectedConfigId}
            onClick={() => void handleVerify()}
            className="w-full inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-500 px-4 py-2.5 text-sm font-semibold text-obsidian transition hover:bg-cyan-400 disabled:opacity-50"
          >
            <ClipboardCheck className="h-4 w-4" />
            {busy ? 'Verifying…' : 'Verify Assembly (PASS / FAIL)'}
          </button>
        </section>

        {/* Verdict & Report */}
        <section className="surface-panel space-y-4 p-5 lg:col-span-6">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Inspection Verdict &amp; Report
          </h2>

          {!result ? (
            <div className="flex min-h-[240px] flex-col items-center justify-center rounded-xl border border-slate-800 bg-obsidian/70 p-6 text-center text-sm text-slate-500">
              Select a rule preset and click Verify Assembly to generate a PASS/FAIL report.
            </div>
          ) : (
            <div className="space-y-4">
              <div
                className={`flex items-center justify-between rounded-xl border p-4 ${
                  result.status === 'PASS'
                    ? 'border-emerald-500/40 bg-emerald-950/25 text-emerald-200'
                    : 'border-rose-500/40 bg-rose-950/25 text-rose-200'
                }`}
              >
                <div className="flex items-center gap-3">
                  {result.status === 'PASS' ? (
                    <CheckCircle2 className="h-6 w-6 text-emerald-400" />
                  ) : (
                    <XCircle className="h-6 w-6 text-rose-400" />
                  )}
                  <div>
                    <p className="text-lg font-semibold">{result.status}</p>
                    <p className="font-mono text-xs opacity-90">{result.inspection_id} · {result.product_id}</p>
                  </div>
                </div>
                <span className="font-mono text-xl font-semibold">
                  {result.compliance_score_percent.toFixed(1)}%
                </span>
              </div>

              <p className="rounded-lg border border-slate-800 bg-obsidian p-3 text-xs leading-relaxed text-slate-300">
                {result.report_summary}
              </p>

              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 text-xs">
                <div className="surface-subtle p-3">
                  <p className="text-slate-400">Missing</p>
                  <p className="mt-1 font-mono text-rose-300">
                    {result.missing_components.length === 0
                      ? 'None'
                      : result.missing_components.map((m) => `${m.label} (${m.difference})`).join(', ')}
                  </p>
                </div>
                <div className="surface-subtle p-3">
                  <p className="text-slate-400">Excess Count</p>
                  <p className="mt-1 font-mono text-amber-300">
                    {result.excess_components.length === 0
                      ? 'None'
                      : result.excess_components.map((e) => `${e.label} (+${e.difference})`).join(', ')}
                  </p>
                </div>
                <div className="surface-subtle p-3">
                  <p className="text-slate-400">Unexpected</p>
                  <p className="mt-1 font-mono text-rose-300">
                    {result.unexpected_components.length === 0
                      ? 'None'
                      : result.unexpected_components.map((u) => `${u.label} (${u.detected})`).join(', ')}
                  </p>
                </div>
              </div>
            </div>
          )}
        </section>
      </div>

      {/* Admin Rule Builder */}
      <section className="surface-panel space-y-4 p-5">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
          Configure Assembly Rules (Admin)
        </h2>
        <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
          <input
            type="text"
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="Rule name (e.g. Gearbox Cover)"
            className="rounded-lg border border-slate-700 bg-obsidian px-3 py-2 text-xs text-slate-200"
          />
          <input
            type="text"
            value={newExpectedJson}
            onChange={(e) => setNewExpectedJson(e.target.value)}
            placeholder='{"bolt": 6, "nut": 6}'
            className="rounded-lg border border-slate-700 bg-obsidian px-3 py-2 font-mono text-xs text-slate-200"
          />
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={newAllowUnexpected}
              onChange={(e) => setNewAllowUnexpected(e.target.checked)}
              className="accent-cyan-400"
            />
            Allow unexpected parts
          </label>
          <button
            type="button"
            disabled={!newName.trim()}
            onClick={() => void handleCreateConfig()}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-2 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20 disabled:opacity-50"
          >
            <Plus className="h-3.5 w-3.5" />
            Save Rule
          </button>
        </div>

        <div className="divide-y divide-slate-800/70">
          {configs.map((cfg) => (
            <div key={cfg.config_id} className="flex items-center justify-between gap-4 py-2.5 text-xs">
              <div>
                <span className="font-medium text-slate-200">{cfg.name}</span>
                <span className="ml-2 font-mono text-slate-400">{JSON.stringify(cfg.expected_components)}</span>
              </div>
              {!cfg.is_default && (
                <button
                  type="button"
                  onClick={() => void handleDeleteConfig(cfg.config_id)}
                  className="text-rose-400 hover:text-rose-300"
                  title="Delete rule"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Inspection History */}
      <section className="surface-panel p-5">
        <div className="flex items-center gap-2">
          <History className="h-4 w-4 text-cyan-400" />
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Assembly Inspection History ({history.length})
          </h2>
        </div>
        {history.length === 0 ? (
          <p className="mt-3 text-xs text-slate-500">No inspections recorded yet.</p>
        ) : (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-3 font-medium">ID</th>
                  <th className="py-2 pr-3 font-medium">Product</th>
                  <th className="py-2 pr-3 font-medium">Rule</th>
                  <th className="py-2 pr-3 font-medium">Result</th>
                  <th className="py-2 font-medium">Compliance</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
                {history.map((item) => (
                  <tr key={item.inspection_id} onClick={() => setResult(item)} className="cursor-pointer hover:bg-navy-900/60">
                    <td className="py-2 pr-3 text-cyan-300">{item.inspection_id}</td>
                    <td className="py-2 pr-3">{item.product_id}</td>
                    <td className="py-2 pr-3 font-sans">{item.config_name}</td>
                    <td className="py-2 pr-3">
                      <StatusBadge variant={item.status === 'PASS' ? 'emerald' : 'rose'}>
                        {item.status}
                      </StatusBadge>
                    </td>
                    <td className="py-2">{item.compliance_score_percent.toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
