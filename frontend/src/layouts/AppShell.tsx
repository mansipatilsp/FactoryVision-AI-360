import type { ReactNode } from 'react';
import {
  Activity,
  Award,
  BarChart3,
  Camera,
  CheckSquare,
  Cpu,
  Factory,
  LayoutDashboard,
  LogIn,
  LogOut,
  RefreshCw,
  ScanEye,
  ShieldCheck,
} from 'lucide-react';
import { StatusBadge } from '../components/StatusBadge';
import type { AuthUser } from '../types/auth';

export type AppTab =
  | 'analytics'
  | 'models'
  | 'twin'
  | 'foundation'
  | 'components'
  | 'assembly'
  | 'defects'
  | 'quality'
  | 'maintenance';

interface AppShellProps {
  activeTab: AppTab;
  onSelectTab: (tab: AppTab) => void;
  connected: boolean;
  loading: boolean;
  onRefresh: () => void;
  user: AuthUser | null;
  onOpenAuth: () => void;
  onLogout: () => void;
  children: ReactNode;
}

const NAV_ITEMS: Array<{ id: AppTab; label: string; icon: typeof Camera }> = [
  { id: 'twin', label: '3D Twin', icon: Cpu },
  { id: 'analytics', label: 'Analytics', icon: BarChart3 },
  { id: 'models', label: 'Models', icon: Award },
  { id: 'components', label: 'Components', icon: Camera },
  { id: 'assembly', label: 'Assembly', icon: CheckSquare },
  { id: 'defects', label: 'Defects', icon: ScanEye },
  { id: 'quality', label: 'Quality ML', icon: ShieldCheck },
  { id: 'maintenance', label: 'Maintenance', icon: Activity },
  { id: 'foundation', label: 'Status', icon: LayoutDashboard },
];

export function AppShell({
  activeTab,
  onSelectTab,
  connected,
  loading,
  onRefresh,
  user,
  onOpenAuth,
  onLogout,
  children,
}: AppShellProps) {
  return (
    <div className="min-h-screen flex flex-col">
      <header className="sticky top-0 z-20 border-b border-slate-800/80 bg-obsidian/90 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-500/40 bg-cyan-500/15 text-cyan-300">
              <Factory className="h-4 w-4" aria-hidden="true" />
            </div>
            <div>
              <p className="text-sm font-semibold tracking-tight text-white">FactoryVision AI 360</p>
              <p className="text-[11px] text-slate-400">v1.0 · All 7 Phases Complete</p>
            </div>
          </div>

          <nav
            aria-label="Primary sections"
            className="flex items-center gap-1 overflow-x-auto rounded-lg border border-slate-800 bg-navy-950 p-1 max-w-full"
          >
            {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                id={`nav-${id}`}
                type="button"
                onClick={() => onSelectTab(id)}
                className={`whitespace-nowrap inline-flex items-center gap-1 rounded-md px-2 py-1 text-xs font-medium transition ${
                  activeTab === id
                    ? 'bg-cyan-500/15 text-cyan-200 border border-cyan-500/30'
                    : 'text-slate-400 hover:text-slate-200 border border-transparent'
                }`}
              >
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                {label}
              </button>
            ))}
          </nav>

          <div className="flex items-center gap-2">
            <StatusBadge variant={loading ? 'slate' : connected ? 'emerald' : 'rose'}>
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  loading ? 'bg-slate-400' : connected ? 'bg-emerald-400' : 'bg-rose-400'
                }`}
              />
              {connected ? 'API' : 'Offline'}
            </StatusBadge>

            {user ? (
              <div className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-navy-900 px-2.5 py-1 text-xs">
                <span className="text-slate-200 max-w-[110px] truncate">{user.full_name}</span>
                <span className="font-mono text-[10px] text-cyan-300 uppercase">{user.role}</span>
                <button type="button" onClick={onLogout} className="text-slate-400 hover:text-rose-300" title="Logout">
                  <LogOut className="h-3.5 w-3.5" />
                </button>
              </div>
            ) : (
              <button
                id="btn-open-auth"
                type="button"
                onClick={onOpenAuth}
                className="inline-flex items-center gap-1 rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-2.5 py-1 text-xs font-medium text-cyan-200 hover:bg-cyan-500/20"
              >
                <LogIn className="h-3 w-3" />
                Sign In
              </button>
            )}

            <button
              id="btn-refresh-status"
              type="button"
              onClick={onRefresh}
              disabled={loading}
              className="inline-flex items-center rounded-lg border border-slate-700 bg-navy-900 p-1.5 text-slate-300 hover:border-cyan-500/50 disabled:opacity-50"
              title="Refresh API status"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-7 sm:px-6">{children}</main>

      <footer className="border-t border-slate-800/70 bg-navy-950/60">
        <div className="mx-auto flex max-w-7xl flex-col items-start justify-between gap-2 px-4 py-4 text-xs text-slate-500 sm:flex-row sm:items-center sm:px-6">
          <span>FactoryVision AI 360 v1.0 · Verified ML metrics, JWT/RBAC &amp; 3D Digital Twin</span>
          <span className="font-mono">FastAPI · SQLAlchemy · PyJWT · Recharts · YOLO · React 18</span>
        </div>
      </footer>
    </div>
  );
}
