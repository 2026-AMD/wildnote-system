import { Check, Clock, ClipboardCheck, MapPin, X } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';

import { driver } from '../api/drivers';
import { useAuthStore } from '../store/authStore';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { Textarea } from '../components/ui/Input';
import { Modal } from '../components/ui/Modal';
import { timeAgo } from '../lib/time';
import type { ModerationItem, ModerationStatus } from '../types';

const QUICK_REASONS = [
  'Inappropriate or offensive language',
  'Spam or promotional content',
  'Misleading or inaccurate information',
  'Violates community guidelines',
];

type Filter = 'all' | ModerationStatus;
type TypeFilter = 'all' | ModerationItem['contentType'];

const FILTERS: { key: Filter; label: string }[] = [
  { key: 'pending', label: 'Pending' },
  { key: 'approved', label: 'Approved' },
  { key: 'rejected', label: 'Rejected' },
  { key: 'deleted', label: 'Deleted' },
  { key: 'all', label: 'All' },
];

const TYPE_FILTERS: { key: TypeFilter; label: string }[] = [
  { key: 'all', label: 'All types' },
  { key: 'post', label: 'Posts' },
  { key: 'comment', label: 'Comments' },
  { key: 'observation', label: 'Observations' },
  { key: 'species_proposal', label: 'Species proposals' },
];

const STATUS_TONE: Record<ModerationStatus, 'warn' | 'ok' | 'danger' | 'neutral'> = {
  pending: 'warn',
  approved: 'ok',
  rejected: 'danger',
  deleted: 'neutral',
};

export function Moderation() {
  const role = useAuthStore((state) => state.user?.role);
  const permissionCodes = useAuthStore((state) => state.permissionCodes);
  const [items, setItems] = useState<ModerationItem[]>([]);
  const [filter, setFilter] = useState<Filter>('pending');
  const [typeFilter, setTypeFilter] = useState<TypeFilter>('all');
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [rejectTarget, setRejectTarget] = useState<ModerationItem | null>(null);
  const [rejectReason, setRejectReason] = useState('');

  useEffect(() => {
    if (busyId) return;
    let cancelled = false;
    let inFlight = false;
    const refresh = () => {
      if (inFlight || document.visibilityState === 'hidden') return;
      inFlight = true;
      void driver.listModeration(permissionCodes)
        .then((rows) => {
          if (!cancelled) {
            setItems(rows);
            setError(null);
          }
        })
        .catch((err: unknown) => {
          if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load moderation queue.');
        })
        .finally(() => {
          inFlight = false;
          if (!cancelled) setLoading(false);
        });
    };
    refresh();
    window.addEventListener('focus', refresh);
    document.addEventListener('visibilitychange', refresh);
    const interval = window.setInterval(refresh, 15_000);
    return () => {
      cancelled = true;
      window.removeEventListener('focus', refresh);
      document.removeEventListener('visibilitychange', refresh);
      window.clearInterval(interval);
    };
  }, [busyId, permissionCodes]);

  const typeItems = useMemo(
    () => (typeFilter === 'all' ? items : items.filter((i) => i.contentType === typeFilter)),
    [items, typeFilter],
  );

  const counts = useMemo(
    () => ({
      pending: typeItems.filter((i) => i.status === 'pending').length,
      approved: typeItems.filter((i) => i.status === 'approved').length,
      rejected: typeItems.filter((i) => i.status === 'rejected').length,
      deleted: typeItems.filter((i) => i.status === 'deleted').length,
      all: typeItems.length,
    }),
    [typeItems],
  );

  const visible = filter === 'all' ? typeItems : typeItems.filter((i) => i.status === filter);

  async function decide(id: string, status: ModerationStatus, reason?: string | null) {
    setBusyId(id);
    setError(null);
    try {
      const current = items.find((item) => item.id === id);
      if (!current) throw new Error('The selected item is no longer in the moderation queue.');
      const updated = await driver.setModerationStatus(current, status, reason);
      setItems((prev) => prev.map((i) => (i.id === id ? updated : i)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update observation status.');
    } finally {
      setBusyId(null);
    }
  }

  function promptReject(item: ModerationItem) {
    setRejectTarget(item);
    setRejectReason(item.moderationReason ?? '');
  }

  async function confirmReject() {
    if (!rejectTarget) return;
    const target = rejectTarget;
    const finalReason = rejectReason.trim() || 'Violates community guidelines';
    setRejectTarget(null);
    setRejectReason('');
    await decide(target.id, 'rejected', finalReason);
  }

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-ink">Content Moderation</h2>
        <p className="mt-0.5 text-[13px] text-ink-muted">
          {role === 'COMMUNITY_MGR'
            ? 'Review community posts and comments.'
            : role === 'SCIENCE_MOD'
              ? 'Review biodiversity observations and species proposals.'
              : 'Review community posts, comments, biodiversity observations and species proposals.'}
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
          {error}
        </p>
      )}

      {/* Summary strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
        {(
          [
            { key: 'pending', label: 'Pending' },
            { key: 'approved', label: 'Approved' },
            { key: 'rejected', label: 'Rejected' },
            { key: 'deleted', label: 'Deleted' },
            { key: 'all', label: 'Total' },
          ] as const
        ).map(({ key, label }) => (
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
              {key === 'pending' && counts.pending > 0 && (
                <span className="h-2 w-2 rounded-full bg-warn animate-pulse" />
              )}
            </p>
          </button>
        ))}
      </div>

      {/* Filter tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-1 rounded-xl border border-line-strong bg-cream p-1 w-fit">
          {FILTERS.map(({ key, label }) => (
            <button
              key={key}
              onClick={() => setFilter(key)}
              className={`rounded-lg px-3.5 py-1.5 text-[13px] font-medium transition-colors ${
                filter === key ? 'bg-forest-900 text-white' : 'text-ink-soft hover:text-ink'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-1 rounded-xl border border-line-strong bg-cream p-1 w-fit">
          {TYPE_FILTERS.map(({ key, label }) => (
            <button
              key={key}
              onClick={() => {
                setTypeFilter(key);
                if (key === 'comment' && filter === 'pending') {
                  setFilter('all');
                }
              }}
              className={`rounded-lg px-3 py-1.5 text-[13px] font-medium transition-colors ${
                typeFilter === key ? 'bg-forest-900 text-white' : 'text-ink-soft hover:text-ink'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Queue */}
      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="h-72 max-w-[300px] animate-pulse rounded-card bg-line/60" />
          ))}
        </div>
      ) : visible.length === 0 ? (
        <Card>
          <EmptyState
            icon={ClipboardCheck}
            title="Queue is clear"
            description="No submissions match this filter right now."
          />
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
          {visible.map((item) => (
            <Card key={item.id} className="w-full max-w-[300px] overflow-hidden">
              <div className="relative flex h-72 items-center justify-center overflow-hidden bg-line">
                {item.thumbnail ? (
                  <>
                    <img
                      src={item.thumbnail}
                      alt=""
                      aria-hidden="true"
                      className="absolute inset-0 h-full w-full scale-110 object-cover opacity-30 blur-md"
                    />
                    <a
                      href={item.thumbnail}
                      target="_blank"
                      rel="noreferrer"
                      title="Click to view full image"
                      className="relative z-10 flex h-full w-full items-center justify-center p-2"
                    >
                      <img
                        src={item.thumbnail}
                        alt={item.species}
                        className="max-h-full max-w-full rounded-lg object-contain shadow-sm"
                      />
                    </a>
                  </>
                ) : (
                  <ClipboardCheck size={30} className="text-ink-muted" />
                )}
                <span className="absolute left-3 top-3 z-20">
                  <Badge tone={STATUS_TONE[item.status]}>{item.status}</Badge>
                </span>
                {item.confidence !== null && (
                  <span className="absolute right-3 top-3 z-20 rounded-full bg-forest-950/75 px-2.5 py-1 text-[11px] font-semibold text-white">
                    AI {item.confidence}%
                  </span>
                )}
              </div>

              <div className="px-4 py-3.5">
                <p className="text-[14px] font-semibold text-ink">{item.species}</p>
                <p className="text-[11px] font-semibold uppercase tracking-wide text-forest-700">
                  {item.contentType === 'post'
                    ? 'Community post'
                    : item.contentType === 'comment'
                      ? 'Comment'
                      : item.contentType === 'species_proposal'
                        ? 'New species proposal'
                        : 'Observation'}
                </p>
                <p className="text-[12px] italic text-ink-muted">{item.scientificName}</p>

                <div className="mt-2.5 space-y-1.5 text-[12.5px] text-ink-soft">
                  <p className="flex items-center gap-1.5">
                    <MapPin size={13} className="shrink-0 text-forest-700" />
                    {item.location}
                  </p>
                  <p className="flex items-center gap-1.5">
                    <Clock size={13} className="shrink-0 text-forest-700" />
                    {timeAgo(item.submittedAt)} · {item.uploaderRef}
                  </p>
                </div>

                {/* Confidence bar */}
                {item.confidence !== null ? (
                  <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-line">
                    <div
                      className={`h-full rounded-full ${
                        item.confidence >= 80 ? 'bg-ok' : item.confidence >= 50 ? 'bg-warn' : 'bg-danger'
                      }`}
                      style={{ width: `${item.confidence}%` }}
                    />
                  </div>
                ) : (
                  <p className="mt-3 text-xs text-ink-muted">No AI confidence score recorded.</p>
                )}

                {item.moderationReason ? (
                  <p className="mt-2.5 rounded-lg bg-danger-bg/80 px-2.5 py-1.5 text-[12px] font-medium text-danger">
                    Reason: {item.moderationReason}
                  </p>
                ) : null}

                {item.status === 'pending' ? (
                  <div className="mt-3.5 flex gap-2">
                    <button
                      onClick={() => void decide(item.id, 'approved')}
                      disabled={busyId === item.id}
                      className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl bg-forest-900 text-[13px] font-semibold text-white transition-colors hover:bg-forest-800 disabled:opacity-50"
                    >
                      <Check size={15} /> Approve
                    </button>
                    <button
                      onClick={() => promptReject(item)}
                      disabled={busyId === item.id}
                      className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl border border-danger bg-danger-bg text-[13px] font-semibold text-danger transition-colors hover:bg-danger hover:text-white disabled:opacity-50"
                    >
                      <X size={15} /> Reject
                    </button>
                  </div>
                ) : item.status === 'approved' ? (
                  <div className="mt-3.5 flex gap-2">
                    {item.contentType !== 'comment' && (
                      <button
                        onClick={() => void decide(item.id, 'pending')}
                        disabled={busyId === item.id}
                        className="h-9 flex-1 rounded-xl border border-line-strong bg-cream text-[13px] font-semibold text-ink-soft transition-colors hover:bg-line disabled:opacity-50"
                      >
                        Restore
                      </button>
                    )}
                    <button
                      onClick={() => promptReject(item)}
                      disabled={busyId === item.id}
                      className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl border border-danger bg-danger-bg text-[13px] font-semibold text-danger transition-colors hover:bg-danger hover:text-white disabled:opacity-50"
                    >
                      <X size={15} /> {item.contentType === 'comment' ? 'Hide comment' : 'Reject'}
                    </button>
                  </div>
                ) : (
                  <div className="mt-3.5 flex gap-2">
                    <button
                      onClick={() => void decide(item.id, item.contentType === 'comment' ? 'approved' : 'pending')}
                      disabled={busyId === item.id}
                      className="h-9 flex-1 rounded-xl border border-line-strong bg-cream text-[13px] font-semibold text-ink-soft transition-colors hover:bg-line disabled:opacity-50"
                    >
                      Restore
                    </button>
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}

      {rejectTarget && (
        <Modal
          open
          title={rejectTarget.contentType === 'comment' ? 'Hide Comment — Enter Reason' : 'Reject Content — Enter Reason'}
          onClose={() => setRejectTarget(null)}
          footer={
            <>
              <Button variant="ghost" onClick={() => setRejectTarget(null)}>
                Cancel
              </Button>
              <Button variant="danger" onClick={() => void confirmReject()}>
                {rejectTarget.contentType === 'comment' ? 'Confirm Hide Comment' : 'Confirm Reject'}
              </Button>
            </>
          }
        >
          <div className="space-y-3">
            <p className="text-[13px] text-ink-muted">
              Content: <span className="font-semibold text-ink">&ldquo;{rejectTarget.species}&rdquo;</span> ({rejectTarget.uploaderRef})
            </p>
            <div className="flex flex-wrap gap-1.5">
              {QUICK_REASONS.map((preset) => (
                <button
                  key={preset}
                  type="button"
                  onClick={() => setRejectReason(preset)}
                  className={`rounded-full border px-2.5 py-1 text-[11.5px] font-medium transition-colors ${
                    rejectReason === preset
                      ? 'border-forest-900 bg-forest-900 text-white'
                      : 'border-line bg-cream text-ink-soft hover:bg-line/60'
                  }`}
                >
                  {preset}
                </button>
              ))}
            </div>
            <Textarea
              label="Moderation reason (notified to user)"
              placeholder="e.g. Inappropriate or offensive comment..."
              value={rejectReason}
              onChange={(e) => setRejectReason(e.target.value)}
            />
          </div>
        </Modal>
      )}
    </div>
  );
}
