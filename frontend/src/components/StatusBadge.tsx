import type { ReactNode } from 'react';

type BadgeVariant = 'emerald' | 'cyan' | 'amber' | 'rose' | 'slate';

interface StatusBadgeProps {
  variant: BadgeVariant;
  children: ReactNode;
}

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  emerald: 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
  cyan: 'bg-cyan-500/10 text-cyan-300 border-cyan-500/30',
  amber: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
  rose: 'bg-rose-500/10 text-rose-300 border-rose-500/30',
  slate: 'bg-slate-500/10 text-slate-300 border-slate-700',
};

export function StatusBadge({ variant, children }: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium tracking-wide ${VARIANT_CLASSES[variant]}`}
    >
      {children}
    </span>
  );
}
