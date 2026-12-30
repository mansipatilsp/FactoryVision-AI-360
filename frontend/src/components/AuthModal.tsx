import { useState } from 'react';
import axios from 'axios';
import { Lock, X } from 'lucide-react';
import { loginUser, registerUser } from '../services/api';
import type { AuthUser } from '../types/auth';

interface AuthModalProps {
  open: boolean;
  onClose: () => void;
  onAuthenticated: (user: AuthUser) => void;
}

export function AuthModal({ open, onClose, onAuthenticated }: AuthModalProps) {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res =
        mode === 'login'
          ? await loginUser({ email, password })
          : await registerUser({ email, full_name: fullName, password });
      localStorage.setItem('fv_token', res.access_token);
      onAuthenticated(res.user);
      onClose();
    } catch (err) {
      setError(
        axios.isAxiosError(err) ? (err.response?.data?.detail ?? err.message) : 'Authentication failed.'
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-sm">
      <div className="surface-panel w-full max-w-md p-6 relative">
        <button
          type="button"
          onClick={onClose}
          className="absolute right-4 top-4 text-slate-400 hover:text-white"
          aria-label="Close sign-in modal"
        >
          <X className="h-4 w-4" />
        </button>

        <div className="flex items-center gap-2 text-cyan-300">
          <Lock className="h-4 w-4" />
          <span className="font-mono text-xs uppercase tracking-wider">JWT Authentication</span>
        </div>
        <h2 className="mt-2 text-xl font-semibold text-white">
          {mode === 'login' ? 'Sign In to FactoryVision' : 'Create Engineer Account'}
        </h2>

        <div className="mt-4 flex gap-1 rounded-lg border border-slate-800 bg-obsidian p-1">
          <button
            type="button"
            onClick={() => setMode('login')}
            className={`flex-1 rounded-md py-1.5 text-xs font-medium transition ${
              mode === 'login' ? 'bg-cyan-500/20 text-cyan-200' : 'text-slate-400'
            }`}
          >
            Login
          </button>
          <button
            type="button"
            onClick={() => setMode('register')}
            className={`flex-1 rounded-md py-1.5 text-xs font-medium transition ${
              mode === 'register' ? 'bg-cyan-500/20 text-cyan-200' : 'text-slate-400'
            }`}
          >
            Register
          </button>
        </div>

        {error && (
          <div className="mt-3 rounded-lg border border-rose-500/40 bg-rose-950/30 px-3 py-2 text-xs text-rose-200">
            {error}
          </div>
        )}

        <form onSubmit={(e) => void handleSubmit(e)} className="mt-4 space-y-3 text-xs">
          {mode === 'register' && (
            <label className="block space-y-1">
              <span className="text-slate-400">Full Name</span>
              <input
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 text-slate-100 focus:border-cyan-500 focus:outline-none"
              />
            </label>
          )}
          <label className="block space-y-1">
            <span className="text-slate-400">Email</span>
            <input
              required
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 text-slate-100 focus:border-cyan-500 focus:outline-none"
            />
          </label>
          <label className="block space-y-1">
            <span className="text-slate-400">Password (min 8 chars)</span>
            <input
              required
              type="password"
              minLength={mode === 'register' ? 8 : 1}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-lg border border-slate-700 bg-obsidian px-3 py-2 text-slate-100 focus:border-cyan-500 focus:outline-none"
            />
          </label>
          <button
            type="submit"
            disabled={busy}
            className="w-full rounded-lg bg-cyan-500 py-2.5 text-sm font-semibold text-obsidian transition hover:bg-cyan-400 disabled:opacity-50"
          >
            {busy ? 'Please wait…' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>
      </div>
    </div>
  );
}
