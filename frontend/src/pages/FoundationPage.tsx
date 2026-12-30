import {
  Activity,
  Cpu,
  Database,
  FolderCheck,
  HardDrive,
  Layers,
  MemoryStick,
  Server,
  ShieldAlert,
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import type { HealthResponse, SystemStatusResponse } from '../types/system';

const ROADMAP_PHASES = [
  { phase: 1, title: 'Foundation', detail: 'Architecture, FastAPI, React + Vite, health telemetry & tests', state: 'done' as const },
  { phase: 2, title: 'Computer Vision', detail: 'Webcam capture, Roboflow + custom automotive dataset, lightweight YOLO', state: 'done' as const },
  { phase: 3, title: 'Assembly & Defects', detail: 'Assembly rules, MVTec AD / AD 2, KolektorSDD, anomaly detection', state: 'done' as const },
  { phase: 4, title: 'Predictive ML', detail: 'AI4I 2020 maintenance, SECOM quality benchmark, sensor simulator', state: 'done' as const },
  { phase: 5, title: 'Database & APIs', detail: 'PostgreSQL, SQLAlchemy, Alembic migrations & full REST endpoints', state: 'done' as const },
  { phase: 6, title: 'Dashboard UI', detail: 'Recharts analytics, Model Performance registry & 3D Digital Twin', state: 'done' as const },
  { phase: 7, title: 'Integration & Deploy', detail: 'JWT auth (scrypt + RBAC), Login UI, exports & final docs', state: 'done' as const },
];

interface FoundationPageProps {
  health: HealthResponse | null;
  status: SystemStatusResponse | null;
  loading: boolean;
  error: string | null;
  lastChecked: string | null;
}

export function FoundationPage({
  health,
  status,
  loading,
  error,
  lastChecked,
}: FoundationPageProps) {
  const hw = status?.hardware;

  return (
    <div className="space-y-8">
      {/* Hero Header */}
      <section className="flex flex-col justify-between gap-4 border-b border-slate-800/80 pb-6 md:flex-row md:items-end">
        <div className="space-y-2">
          <h1 className="text-2xl font-semibold tracking-tight text-white sm:text-3xl">
            Platform System &amp; Phase Status
          </h1>
          <p className="max-w-2xl text-sm leading-relaxed text-slate-400">
            Live connectivity and host readiness check between React + Vite and FastAPI.
            Module 1 (Component Recognition) is active in Phase 2; Modules 2–6 remain scheduled
            until their phases are implemented.
          </p>
        </div>
        <div className="text-left md:text-right">
          <p className="text-xs uppercase tracking-wider text-slate-500">Last Verified</p>
          <p className="font-mono text-sm text-slate-200">{lastChecked ?? '—'}</p>
        </div>
      </section>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-3 rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-sm text-rose-200"
        >
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-rose-400" aria-hidden="true" />
          <div>
            <p className="font-medium">Unable to verify FastAPI backend</p>
            <p className="mt-1 font-mono text-xs text-rose-300/90">{error}</p>
          </div>
        </div>
      )}

      {/* Real-Time Backend & Host Telemetry */}
      <section aria-labelledby="telemetry-heading" className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 id="telemetry-heading" className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Live Backend Telemetry
          </h2>
          {health && (
            <span className="font-mono text-xs text-cyan-300">
              GET /api/health · {health.version}
            </span>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="surface-panel p-4">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-medium">Backend Service</span>
              <Server className="h-4 w-4 text-cyan-400" aria-hidden="true" />
            </div>
            <p className="mt-2 font-mono text-lg font-semibold text-white">
              {health ? 'Healthy (200)' : loading ? 'Checking…' : 'Offline'}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {health ? `Phase ${health.phase} · ${health.environment}` : 'Awaiting FastAPI response'}
            </p>
          </div>

          <div className="surface-panel p-4">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-medium">Host RAM Available</span>
              <MemoryStick className="h-4 w-4 text-blue-400" aria-hidden="true" />
            </div>
            <p className="mt-2 font-mono text-lg font-semibold text-white">
              {hw ? `${hw.ram_available_gb.toFixed(2)} / ${hw.ram_total_gb.toFixed(2)} GB` : '—'}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {hw
                ? `${hw.ram_used_percent}% used · low_ram_mode=${String(hw.low_ram_mode)}`
                : 'Read live via psutil'}
            </p>
          </div>

          <div className="surface-panel p-4">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-medium">Disk Space Free</span>
              <HardDrive className="h-4 w-4 text-cyan-400" aria-hidden="true" />
            </div>
            <p className="mt-2 font-mono text-lg font-semibold text-white">
              {hw ? `${hw.disk_free_gb.toFixed(1)} GB` : '—'}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {hw ? `of ${hw.disk_total_gb.toFixed(1)} GB total volume` : 'Checked prior to dataset downloads'}
            </p>
          </div>

          <div className="surface-panel p-4">
            <div className="flex items-center justify-between text-slate-400">
              <span className="text-xs font-medium">Runtime &amp; CPU</span>
              <Cpu className="h-4 w-4 text-blue-400" aria-hidden="true" />
            </div>
            <p className="mt-2 font-mono text-lg font-semibold text-white">
              {hw ? `Python ${hw.python_version}` : '—'}
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {hw ? `${hw.os_name} (${hw.architecture}) · ${hw.cpu_cores_logical} cores` : 'Host platform metadata'}
            </p>
          </div>
        </div>
      </section>

      <section className="grid grid-cols-1 gap-4 md:grid-cols-2">
        <div className="surface-panel flex items-center justify-between gap-4 p-4">
          <div className="flex items-center gap-3">
            <Database className="h-5 w-5 text-slate-400" aria-hidden="true" />
            <div>
              <p className="text-sm font-medium text-white">PostgreSQL + SQLAlchemy</p>
              <p className="text-xs text-slate-400">
                Compose file ready; deferred to Phase 5 (JSONL history used for Phase 2).
              </p>
            </div>
          </div>
          <StatusBadge variant="slate">Phase 5</StatusBadge>
        </div>

        <div className="surface-panel flex items-center justify-between gap-4 p-4">
          <div className="flex items-center gap-3">
            <Activity className="h-5 w-5 text-cyan-400" aria-hidden="true" />
            <div>
              <p className="text-sm font-medium text-white">AI / CV Model Inference</p>
              <p className="text-xs text-slate-400">
                Module 1 YOLO API ready (lazy loaded). Train custom weights for automotive parts.
              </p>
            </div>
          </div>
          <StatusBadge variant="cyan">Module 1 Active</StatusBadge>
        </div>
      </section>

      {/* Six AI Modules Architecture Registry */}
      <section aria-labelledby="modules-heading" className="space-y-3">
        <div className="flex items-center gap-2">
          <Layers className="h-4 w-4 text-cyan-400" aria-hidden="true" />
          <h2 id="modules-heading" className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Six AI Modules — Architecture &amp; Data Scope
          </h2>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {(status?.modules ?? []).map((mod) => (
            <article key={mod.key} className="surface-panel flex flex-col justify-between p-5">
              <div>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-xs text-cyan-400">MODULE 0{mod.id}</span>
                  <StatusBadge variant={mod.status === 'active' ? 'emerald' : 'slate'}>
                    {mod.status === 'active' ? 'Active' : `Phase ${mod.target_phase}`}
                  </StatusBadge>
                </div>
                <h3 className="mt-2 text-base font-semibold text-white">{mod.name}</h3>
                <p className="mt-2 text-xs leading-relaxed text-slate-300">
                  <span className="text-slate-500">Sources:</span> {mod.primary_data_sources}
                </p>
              </div>
              <div className="mt-4 space-y-2 border-t border-slate-800/80 pt-3">
                <p className="font-mono text-[11px] text-slate-400">{mod.dataset_dir}/</p>
                <p className="text-xs leading-relaxed text-amber-200/80">{mod.data_disclaimer}</p>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="surface-panel p-5">
          <div className="flex items-center gap-2">
            <FolderCheck className="h-4 w-4 text-cyan-400" aria-hidden="true" />
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
              Centralized Dataset Directories
            </h2>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Verified directly by FastAPI on disk. Raw files remain gitignored.
          </p>
          <div className="mt-4 divide-y divide-slate-800/80">
            {(status?.datasets ?? []).map((ds) => (
              <div key={ds.name} className="flex items-center justify-between py-2.5 text-xs">
                <span className="font-mono text-slate-200">{ds.path}/</span>
                <div className="flex items-center gap-3">
                  <span className="text-slate-500">{ds.file_count} data files</span>
                  <StatusBadge variant={ds.exists ? 'cyan' : 'rose'}>
                    {ds.exists ? 'Ready' : 'Missing'}
                  </StatusBadge>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="surface-panel p-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-300">
            Development Roadmap
          </h2>
          <ol className="mt-4 space-y-3">
            {ROADMAP_PHASES.map((item) => (
              <li key={item.phase} className="flex items-start justify-between gap-3 text-xs">
                <div>
                  <p className="font-medium text-slate-100">
                    <span className="mr-2 font-mono text-cyan-400">P{item.phase}</span>
                    {item.title}
                  </p>
                  <p className="mt-0.5 text-slate-400">{item.detail}</p>
                </div>
                <StatusBadge
                  variant={item.state === 'done' ? 'emerald' : item.state === 'active' ? 'cyan' : 'slate'}
                >
                  {item.state === 'done' ? 'Done' : item.state === 'active' ? 'Active' : 'Pending'}
                </StatusBadge>
              </li>
            ))}
          </ol>
        </div>
      </section>
    </div>
  );
}
