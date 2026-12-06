import { Check, Eye, Flag, MessageSquare, Send, X } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';

import { driver } from '../api/drivers';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { timeAgo } from '../lib/time';
import type {
  ContentReport,
  ReportStatus,
  SupportTicket,
  SupportTicketCategory,
  SupportTicketDetail,
  SupportTicketStatus,
} from '../types';

type ActiveTab = 'reports' | 'tickets';
type Filter = 'all' | ReportStatus;
type TicketFilter = 'all' | SupportTicketStatus;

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

const TICKET_SUMMARY: { key: TicketFilter; label: string }[] = [
  { key: 'open', label: 'Open' },
  { key: 'in_progress', label: 'In progress' },
  { key: 'resolved', label: 'Resolved' },
  { key: 'closed', label: 'Closed' },
  { key: 'all', label: 'Total' },
];

const TICKET_STATUS_TONE: Record<SupportTicketStatus, 'warn' | 'info' | 'ok' | 'neutral'> = {
  open: 'warn',
  in_progress: 'info',
  resolved: 'ok',
  closed: 'neutral',
};

const TICKET_STATUS_LABEL: Record<SupportTicketStatus, string> = {
  open: 'Open',
  in_progress: 'In progress',
  resolved: 'Resolved',
  closed: 'Closed',
};

const TICKET_CATEGORY_LABEL: Record<SupportTicketCategory, string> = {
  bug: 'Bug',
  account: 'Account',
  feature: 'Feature / Data',
  other: 'Other',
};

function reasonLabel(code: string): string {
  const text = code.replace(/_/g, ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
}

function refLabel(ref: string | null, fallback: string): string {
  return ref ? `User ${ref.slice(0, 8)}` : fallback;
}

export function Reports() {
  const [activeTab, setActiveTab] = useState<ActiveTab>('reports');

  const [items, setItems] = useState<ContentReport[]>([]);
  const [loadingReports, setLoadingReports] = useState(true);
  const [reportError, setReportError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [filter, setFilter] = useState<Filter>('open');
  const [composer, setComposer] = useState<{ id: string; action: 'resolved' | 'dismissed' } | null>(null);
  const [resolution, setResolution] = useState('');

  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [loadingTickets, setLoadingTickets] = useState(true);
  const [ticketError, setTicketError] = useState<string | null>(null);
  const [ticketFilter, setTicketFilter] = useState<TicketFilter>('open');
  const [busyTicketId, setBusyTicketId] = useState<string | null>(null);
  const [expandedTicketId, setExpandedTicketId] = useState<string | null>(null);
  const [ticketDetails, setTicketDetails] = useState<Record<string, SupportTicketDetail>>({});
  const [loadingDetailId, setLoadingDetailId] = useState<string | null>(null);
  const [replyDrafts, setReplyDrafts] = useState<Record<string, string>>({});

  const loadReports = useCallback(async () => {
    try {
      const groups = await Promise.all(STATUSES.map((status) => driver.listReports(status)));
      setItems(groups.flat());
      setReportError(null);
    } catch (err) {
      setReportError(err instanceof Error ? err.message : 'Could not load reports.');
    } finally {
      setLoadingReports(false);
    }
  }, []);

  const loadTickets = useCallback(async () => {
    try {
      const rows = await driver.listSupportTickets();
      setTickets(rows);
      setTicketError(null);
    } catch (err) {
      setTicketError(err instanceof Error ? err.message : 'Could not load support tickets.');
    } finally {
      setLoadingTickets(false);
    }
  }, []);

  useEffect(() => {
    void Promise.all([loadReports(), loadTickets()]);
  }, [loadReports, loadTickets]);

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

  const ticketCounts = useMemo(
    () => ({
      open: tickets.filter((t) => t.status === 'open').length,
      in_progress: tickets.filter((t) => t.status === 'in_progress').length,
      resolved: tickets.filter((t) => t.status === 'resolved').length,
      closed: tickets.filter((t) => t.status === 'closed').length,
      all: tickets.length,
    }),
    [tickets],
  );

  const visible = filter === 'all' ? items : items.filter((i) => i.status === filter);
  const visibleTickets =
    ticketFilter === 'all' ? tickets : tickets.filter((t) => t.status === ticketFilter);

  async function submit(
    report: ContentReport,
    status: Exclude<ReportStatus, 'open'>,
    text?: string,
  ) {
    setBusyId(report.id);
    setReportError(null);
    try {
      await driver.reviewReport(report.id, status, text ?? null);
      setComposer(null);
      setResolution('');
      await loadReports();
    } catch (err) {
      setReportError(err instanceof Error ? err.message : 'Could not update the report.');
    } finally {
      setBusyId(null);
    }
  }

  function openComposer(report: ContentReport, action: 'resolved' | 'dismissed') {
    setComposer({ id: report.id, action });
    setResolution('');
  }

  async function fetchTicketDetail(id: string) {
    setLoadingDetailId(id);
    try {
      const detail = await driver.getSupportTicket(id);
      setTicketDetails((prev) => ({ ...prev, [id]: detail }));
    } catch (err) {
      setTicketError(err instanceof Error ? err.message : 'Could not load ticket conversation.');
    } finally {
      setLoadingDetailId(null);
    }
  }

  function toggleExpandTicket(id: string) {
    if (expandedTicketId === id) {
      setExpandedTicketId(null);
      return;
    }
    setExpandedTicketId(id);
    if (!ticketDetails[id]) {
      void fetchTicketDetail(id);
    }
  }

  async function sendTicketReply(ticket: SupportTicket) {
    const body = (replyDrafts[ticket.id] ?? '').trim();
    if (!body) return;
    setBusyTicketId(ticket.id);
    setTicketError(null);
    try {
      await driver.replySupportTicket(ticket.id, body);
      setReplyDrafts((prev) => ({ ...prev, [ticket.id]: '' }));
      await Promise.all([loadTickets(), fetchTicketDetail(ticket.id)]);
    } catch (err) {
      setTicketError(err instanceof Error ? err.message : 'Could not send ticket reply.');
    } finally {
      setBusyTicketId(null);
    }
  }

  async function changeTicketStatus(ticket: SupportTicket, status: SupportTicketStatus) {
    setBusyTicketId(ticket.id);
    setTicketError(null);
    try {
      await driver.updateSupportTicketStatus(ticket.id, status);
      await loadTickets();
      if (expandedTicketId === ticket.id || ticketDetails[ticket.id]) {
        await fetchTicketDetail(ticket.id);
      }
    } catch (err) {
      setTicketError(err instanceof Error ? err.message : 'Could not update ticket status.');
    } finally {
      setBusyTicketId(null);
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-ink">Content Reports & Support</h2>
          <p className="mt-0.5 text-[13px] text-ink-muted">
            {activeTab === 'reports'
              ? 'Triage reports filed by community members against posts and comments.'
              : 'Review bug reports and support tickets submitted from the citizen app.'}
          </p>
        </div>

        <div className="inline-flex rounded-xl border border-line bg-panel p-1">
          <button
            type="button"
            onClick={() => setActiveTab('reports')}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-1.5 text-[13px] font-semibold transition-colors ${
              activeTab === 'reports'
                ? 'bg-forest-900 text-white shadow-sm'
                : 'text-ink-soft hover:text-ink'
            }`}
          >
            Content Reports
            <span
              className={`rounded-full px-1.5 py-0.5 text-[11px] font-bold ${
                activeTab === 'reports' ? 'bg-white/20 text-white' : 'bg-line text-ink-soft'
              }`}
            >
              {counts.open}
            </span>
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('tickets')}
            className={`flex items-center gap-2 rounded-lg px-3.5 py-1.5 text-[13px] font-semibold transition-colors ${
              activeTab === 'tickets'
                ? 'bg-forest-900 text-white shadow-sm'
                : 'text-ink-soft hover:text-ink'
            }`}
          >
            Support Tickets
            <span
              className={`rounded-full px-1.5 py-0.5 text-[11px] font-bold ${
                activeTab === 'tickets' ? 'bg-white/20 text-white' : 'bg-line text-ink-soft'
              }`}
            >
              {ticketCounts.open}
            </span>
          </button>
        </div>
      </div>

      {activeTab === 'reports' ? (
        <>
          {reportError && (
            <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
              {reportError}
            </p>
          )}

          {/* Summary strip */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            {SUMMARY.map(({ key, label }) => (
              <button
                key={key}
                type="button"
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
          {loadingReports ? (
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
                            type="button"
                            onClick={() => void submit(report, composer.action, resolution)}
                            disabled={busyId === report.id}
                            className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl bg-forest-900 text-[13px] font-semibold text-white transition-colors hover:bg-forest-800 disabled:opacity-50"
                          >
                            <Check size={15} /> Confirm
                          </button>
                          <button
                            type="button"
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
                          type="button"
                          onClick={() => void submit(report, 'in_review')}
                          disabled={busyId === report.id}
                          className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl border border-line-strong bg-cream text-[13px] font-semibold text-ink-soft transition-colors hover:bg-line disabled:opacity-50"
                        >
                          <Eye size={15} /> Review
                        </button>
                        <button
                          type="button"
                          onClick={() => openComposer(report, 'resolved')}
                          disabled={busyId === report.id}
                          className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl bg-forest-900 text-[13px] font-semibold text-white transition-colors hover:bg-forest-800 disabled:opacity-50"
                        >
                          <Check size={15} /> Resolve
                        </button>
                        <button
                          type="button"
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
                          type="button"
                          onClick={() => openComposer(report, 'resolved')}
                          disabled={busyId === report.id}
                          className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl bg-forest-900 text-[13px] font-semibold text-white transition-colors hover:bg-forest-800 disabled:opacity-50"
                        >
                          <Check size={15} /> Resolve
                        </button>
                        <button
                          type="button"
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
        </>
      ) : (
        <>
          {ticketError && (
            <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
              {ticketError}
            </p>
          )}

          {/* Support Ticket summary strip */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
            {TICKET_SUMMARY.map(({ key, label }) => (
              <button
                key={key}
                type="button"
                onClick={() => setTicketFilter(key)}
                className={`rounded-card border px-4 py-3 text-left transition-colors ${
                  ticketFilter === key
                    ? 'border-forest-900 bg-panel shadow-card'
                    : 'border-line bg-panel/60 hover:bg-panel'
                }`}
              >
                <p className="text-[12px] font-medium text-ink-muted">{label}</p>
                <p className="mt-1 flex items-center gap-2 text-xl font-bold text-ink">
                  {ticketCounts[key]}
                  {key === 'open' && ticketCounts.open > 0 && (
                    <span className="h-2 w-2 rounded-full bg-warn animate-pulse" />
                  )}
                </p>
              </button>
            ))}
          </div>

          {loadingTickets ? (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {[0, 1, 2].map((i) => (
                <div key={i} className="h-56 animate-pulse rounded-card bg-line/60" />
              ))}
            </div>
          ) : visibleTickets.length === 0 ? (
            <Card>
              <EmptyState
                icon={MessageSquare}
                title="No support tickets"
                description="Nothing needs attention under this filter right now."
              />
            </Card>
          ) : (
            <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {visibleTickets.map((ticket) => {
                const expanded = expandedTicketId === ticket.id;
                const detail = ticketDetails[ticket.id];
                const draft = replyDrafts[ticket.id] ?? '';
                return (
                  <Card key={ticket.id} className="flex flex-col px-4 py-3.5">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <Badge tone="info">{TICKET_CATEGORY_LABEL[ticket.category] ?? ticket.category}</Badge>
                        <Badge tone={TICKET_STATUS_TONE[ticket.status]}>
                          {TICKET_STATUS_LABEL[ticket.status]}
                        </Badge>
                      </div>
                      <span className="text-[11px] font-semibold uppercase tracking-wide text-forest-700">
                        {ticket.messageCount} {ticket.messageCount === 1 ? 'reply' : 'replies'}
                      </span>
                    </div>

                    <h3 className="mt-2.5 text-[14.5px] font-semibold text-ink">{ticket.subject}</h3>

                    <div className="mt-2 space-y-1 text-[12.5px] text-ink-soft">
                      <p>{ticket.displayName?.trim() || refLabel(ticket.userId, 'Unknown user')}</p>
                      <p>Filed {timeAgo(ticket.createdAt)}</p>
                    </div>

                    {expanded && (
                      <div className="mt-3 space-y-2.5 rounded-xl border border-line bg-cream p-3 text-[12.5px]">
                        {loadingDetailId === ticket.id && !detail ? (
                          <p className="text-ink-muted">Loading message...</p>
                        ) : detail ? (
                          <>
                            <div>
                              <p className="text-[11px] font-semibold uppercase tracking-wide text-ink-muted">
                                User message
                              </p>
                              <p className="mt-1 whitespace-pre-wrap text-ink">{detail.message}</p>
                            </div>

                            {detail.messages.length > 0 && (
                              <div className="space-y-2 border-t border-line pt-2">
                                {detail.messages.map((msg) => (
                                  <div
                                    key={msg.id}
                                    className={`rounded-lg px-2.5 py-2 ${
                                      msg.isStaff ? 'bg-forest-900/10 text-ink' : 'bg-panel text-ink-soft'
                                    }`}
                                  >
                                    <div className="flex items-center justify-between gap-2 text-[11px] font-semibold">
                                      <span>
                                        {msg.isStaff ? 'Staff' : msg.displayName?.trim() || 'User'}
                                      </span>
                                      <span className="font-normal text-ink-muted">
                                        {timeAgo(msg.createdAt)}
                                      </span>
                                    </div>
                                    <p className="mt-1 whitespace-pre-wrap">{msg.body}</p>
                                  </div>
                                ))}
                              </div>
                            )}

                            <div className="space-y-2 border-t border-line pt-2">
                              <textarea
                                value={draft}
                                onChange={(e) =>
                                  setReplyDrafts((prev) => ({ ...prev, [ticket.id]: e.target.value }))
                                }
                                maxLength={5000}
                                rows={2}
                                placeholder="Write a reply..."
                                className="w-full resize-none rounded-xl border border-line-strong bg-panel px-3 py-2 text-[13px] text-ink placeholder:text-ink-muted focus:border-forest-900 focus:outline-none"
                              />
                              <button
                                type="button"
                                onClick={() => void sendTicketReply(ticket)}
                                disabled={busyTicketId === ticket.id || !draft.trim()}
                                className="flex h-8 w-full items-center justify-center gap-1.5 rounded-xl bg-forest-900 text-[12.5px] font-semibold text-white transition-colors hover:bg-forest-800 disabled:opacity-50"
                              >
                                <Send size={13} /> Send Reply
                              </button>
                            </div>
                          </>
                        ) : null}
                      </div>
                    )}

                    <div className="mt-3.5 flex-1" />

                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        onClick={() => toggleExpandTicket(ticket.id)}
                        className="flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl border border-line-strong bg-cream px-2.5 text-[12.5px] font-semibold text-ink-soft transition-colors hover:bg-line"
                      >
                        <MessageSquare size={14} /> {expanded ? 'Hide' : 'View & Reply'}
                      </button>

                      {ticket.status === 'open' && (
                        <button
                          type="button"
                          onClick={() => void changeTicketStatus(ticket, 'in_progress')}
                          disabled={busyTicketId === ticket.id}
                          className="flex h-9 items-center justify-center gap-1 rounded-xl border border-line-strong bg-cream px-3 text-[12.5px] font-semibold text-ink-soft transition-colors hover:bg-line disabled:opacity-50"
                        >
                          <Eye size={14} /> Start
                        </button>
                      )}

                      {(ticket.status === 'open' || ticket.status === 'in_progress') && (
                        <>
                          <button
                            type="button"
                            onClick={() => void changeTicketStatus(ticket, 'resolved')}
                            disabled={busyTicketId === ticket.id}
                            className="flex h-9 items-center justify-center gap-1 rounded-xl bg-forest-900 px-3 text-[12.5px] font-semibold text-white transition-colors hover:bg-forest-800 disabled:opacity-50"
                          >
                            <Check size={14} /> Resolve
                          </button>
                          <button
                            type="button"
                            onClick={() => void changeTicketStatus(ticket, 'closed')}
                            disabled={busyTicketId === ticket.id}
                            className="flex h-9 w-10 items-center justify-center rounded-xl border border-danger bg-danger-bg text-[12.5px] font-semibold text-danger transition-colors hover:bg-danger hover:text-white disabled:opacity-50"
                            title="Close ticket"
                            aria-label="Close ticket"
                          >
                            <X size={14} />
                          </button>
                        </>
                      )}
                    </div>
                  </Card>
                );
              })}
            </div>
          )}
        </>
      )}
    </div>
  );
}
