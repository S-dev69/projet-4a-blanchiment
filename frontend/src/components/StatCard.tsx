import type { ReactNode } from 'react';

interface Props {
  label: string;
  value: string;
  sub?: string;
  icon: ReactNode;
}

export default function StatCard({ label, value, sub, icon }: Props) {
  return (
    <div className="card animate-fadeIn p-4">
      <div className="flex items-start justify-between gap-2">
        <div className="min-w-0">
          <div className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-muted">{label}</div>
          <div className="text-2xl font-extrabold leading-none text-ink">{value}</div>
          {sub && <div className="mt-1.5 text-xs text-ink-2">{sub}</div>}
        </div>
        <div className="shrink-0 rounded-lg bg-accent-soft p-2 text-accent">{icon}</div>
      </div>
    </div>
  );
}
