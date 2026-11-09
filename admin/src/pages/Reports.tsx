import { Check, Eye, Flag, X } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';

import { driver } from '../api/drivers';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { timeAgo } from '../lib/time';
import type { ContentReport, ReportStatus } from '../types';

type Filter = 'all' | ReportStatus;

const STATUSES: ReportStatus[] = ['open', 'in_review', 'resolved', 'dismissed'];

const SUMMARY: { key: Filter; label: string }[] = [
  { key: 'open', label: 'Open' },
  { key: 'in_review', label: 'In review' },
  { key: 'resolved', label: 'Resolved' },
  { key: 'dismissed', label: 'Dismissed' },
  { key: 'all', label: 'Total' },
];

const STATUS_TONE: Record<ReportStatus, 'warn' | 'info' | 'ok' | 'neutral'> = {
  open: 'warn',
  in_review: 'info',
  resolved: 'ok',
  dismissed: 'neutral',
};

const STATUS_LABEL: Record<ReportStatus, string> = {
  open: 'Open',
  in_review: 'In review',
  resolved: 'Resolved',
  dismissed: 'Dismissed',
};

function reasonLabel(code: string): string {
  const text = code.replace(/_/g, ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function refLabel(ref: string | null, fallback: string): string {
  return ref ? `User ${ref.slice(0, 8)}` : fallback;
}

export function Reports() {
  const [items, setItems] = useState<ContentReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [filter, setFilter] = useState<Filter>('open');
  const [composer, setComposer] = useState<{ id: string; action: 'resolved' | 'dismissed' } | null>(null);
  const [resolution, setResolution] = useState('');

  const load = useCallback(async () => {
    try {
      const groups = await Promise.all(STATUSES.map((status) => driver.listReports(status)));
      setItems(groups.flat());
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load reports.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const counts = useMemo(
    () => ({
      open: items.filter((i) => i.status === 'open').length,
      in_review: items.filter((i) => i.status === 'in_review').length,
      resolved: items.filter((i) => i.status === 'resolved').length,
      dismissed: items.filter((i) => i.status === 'dismissed').length,
      all: items.length,
    }),
    [items],
  );

  const visible = filter === 'all' ? items : items.filter((i) => i.status === filter);

  async function submit(
    report: ContentReport,
    status: Exclude<ReportStatus, 'open'>,
    text?: string,
  ) {
    setBusyId(report.id);
    setError(null);
    try {
      await driver.reviewReport(report.id, status, text ?? null);
      setComposer(null);
      setResolution('');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update the report.');
    } finally {
      setBusyId(null);
    }
  }

  function openComposer(report: ContentReport, action: 'resolved' | 'dismissed') {
    setComposer({ id: report.id, action });
    setResolution('');
  }

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-ink">Content Reports</h2>
        <p className="mt-0.5 text-[13px] text-ink-muted">
          Triage reports filed by community members against posts and comments.
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
          {error}
        </p>
      )}

      {/* Summary strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        {SUMMARY.map(({ key, label }) => (
          <button
            key={key}
            onClick={() => setFilter(key)}
            className={`rounded-card border px-4 py-3 text-left transition-colors ${
              filter === key
                ? 'border-forest-900 bg-panel shadow-card'
                : 'border-line bg-panel/60 hover:bg-panel'
            }`}
          >
            <p className="text-[12px] font-medium text-ink-muted">{label}</p>
            <p className="mt-1 flex items-center gap-2 text-xl font-bold text-ink">
              {counts[key]}
              {key === 'open' && counts.open > 0 && (
                <span className="h-2 w-2 rounded-full bg-warn animate-pulse" />
              )}
            </p>
          </button>
        ))}
      </div>

      {/* Queue */}
      {loading ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-56 animate-pulse rounded-card bg-line/60" />
          ))}
        </div>
      ) : visible.length === 0 ? (
        <Card>
          <EmptyState
            icon={Flag}
            title="No reports"
            description="Nothing needs triage under this filter right now."
          />
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {visible.map((report) => {
            const composing = composer?.id === report.id;
            return (
              <Card key={report.id} className="flex flex-col px-4 py-3.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge tone="info">{reasonLabel(report.reasonCode)}</Badge>
                    <Badge tone={STATUS_TONE[report.status]}>{STATUS_LABEL[report.status]}</Badge>
                  </div>
                  <span className="text-[11px] font-semibold uppercase tracking-wide text-forest-700">
                    {report.subjectType}
                  </span>
                </div>

                <p className="mt-2.5 text-[13.5px] text-ink">
                  {report.details?.trim() ? report.details : 'No details provided.'}
                </p>

                <div className="mt-2.5 space-y-1.5 text-[12.5px] text-ink-soft">
                  <p>
                    Subject <span className="font-mono">{report.subjectId.slice(0, 8)}</span>
                  </p>
                  <p>{refLabel(report.reporterUserId, 'Unknown reporter')}</p>
                  <p>Filed {timeAgo(report.createdAt)}</p>
                </div>

                {report.resolution && (
                  <p className="mt-2.5 rounded-xl bg-cream px-3 py-2 text-[12.5px] text-ink-soft">
                    <span className="font-semibold text-ink">Resolution:</span> {report.resolution}
                  </p>
                )}

                <div className="mt-3.5 flex-1" />

                {composing ? (
                  <div className="space-y-2">
                    <textarea
                      value={resolution}
                      onChange={(e) => setResolution(e.target.value)}
                      maxLength={2000}
                      rows={3}
                      placeholder="Resolution note (optional)"
                      className="w-full resize-none rounded-xl border border-line-strong bg-cream px-3 py-2 text-[13px] text-ink placeholder:text-ink-muted focus:border-forest-900 focus:outline-none"
                    />
                    <div className="flex gap-2">
                      <button
                        onClick={() => void submit(report, composer.action, resolution)}
                        disabled={busyId === report.id}
                        className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl bg-forest-900 text-[13px] font-semibold text-white transition-colors hover:bg-forest-800 disabled:opacity-50"
                      >
                        <Check size={15} /> Confirm
                      </button>
                      <button
                        onClick={() => {
                          setComposer(null);
                          setResolution('');
                        }}
                        disabled={busyId === report.id}
                        className="h-9 flex-1 rounded-xl border border-line-strong bg-cream text-[13px] font-semibold text-ink-soft transition-colors hover:bg-line disabled:opacity-50"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : report.status === 'open' ? (
                  <div className="flex gap-2">
                    <button
                      onClick={() => void submit(report, 'in_review')}
                      disabled={busyId === report.id}
                      className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl border border-line-strong bg-cream text-[13px] font-semibold text-ink-soft transition-colors hover:bg-line disabled:opacity-50"
                    >
                      <Eye size={15} /> Review
                    </button>
                    <button
                      onClick={() => openComposer(report, 'resolved')}
                      disabled={busyId === report.id}
                      className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl bg-forest-900 text-[13px] font-semibold text-white transition-colors hover:bg-forest-800 disabled:opacity-50"
                    >
                      <Check size={15} /> Resolve
                    </button>
                    <button
                      onClick={() => openComposer(report, 'dismissed')}
                      disabled={busyId === report.id}
                      className="flex h-9 w-11 items-center justify-center rounded-xl border border-danger bg-danger-bg text-[13px] font-semibold text-danger transition-colors hover:bg-danger hover:text-white disabled:opacity-50"
                      title="Dismiss report"
                      aria-label="Dismiss report"
                    >
                      <X size={15} />
                    </button>
                  </div>
                ) : report.status === 'in_review' ? (
                  <div className="flex gap-2">
                    <button
                      onClick={() => openComposer(report, 'resolved')}
                      disabled={busyId === report.id}
                      className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl bg-forest-900 text-[13px] font-semibold text-white transition-colors hover:bg-forest-800 disabled:opacity-50"
                    >
                      <Check size={15} /> Resolve
                    </button>
                    <button
                      onClick={() => openComposer(report, 'dismissed')}
                      disabled={busyId === report.id}
                      className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl border border-danger bg-danger-bg text-[13px] font-semibold text-danger transition-colors hover:bg-danger hover:text-white disabled:opacity-50"
                    >
                      <X size={15} /> Dismiss
                    </button>
                  </div>
                ) : (
                  <p className="text-[12px] text-ink-muted">Closed {timeAgo(report.updatedAt)}</p>
                )}
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
