import type { StatCardData } from '../../types';

export function StatCard({ stat }: { stat: StatCardData }) {
  return (
    <div className="rounded-card bg-panel border border-line shadow-card px-5 py-4">
      <p className="text-[13px] font-medium text-ink-muted">{stat.label}</p>
      <div className="mt-1.5 flex items-end justify-between gap-2">
        <p className="text-2xl font-bold tracking-tight text-ink">{stat.value}</p>
        <p className="text-right text-[11px] text-ink-muted">{stat.delta}</p>
      </div>
    </div>
  );
}
