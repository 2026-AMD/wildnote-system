import { Bot, Database, MessageSquareText } from 'lucide-react';
import { useEffect, useMemo, useState } from 'react';

import { driver } from '../api/drivers';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import type { ScanFeedback } from '../types';

export function AiFeedback() {
  const [feedback, setFeedback] = useState<ScanFeedback[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void driver.listScanReports()
      .then((result) => {
        if (!cancelled) {
          setFeedback(result.items);
          setTotal(result.total);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load scan feedback.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const feedbackTypes = useMemo(
    () => [...new Set(feedback.map((item) => item.feedbackType))],
    [feedback],
  );

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-ink">AI Feedback</h2>
        <p className="mt-0.5 text-[13px] text-ink-muted">
          Feedback submitted for real AI scans. This view does not schedule model training.
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
          {error}
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <Card className="px-5 py-4">
          <p className="text-[12px] text-ink-muted">Recorded feedback</p>
          <p className="mt-1 text-2xl font-bold text-ink">{total}</p>
        </Card>
        <Card className="px-5 py-4">
          <p className="text-[12px] text-ink-muted">Categories in latest {feedback.length}</p>
          <div className="mt-2 flex flex-wrap gap-2">
            {feedbackTypes.length ? feedbackTypes.map((type) => (
              <Badge key={type} tone="info">
                {type}: {feedback.filter((item) => item.feedbackType === type).length}
              </Badge>
            )) : <span className="text-[13px] text-ink-muted">None recorded</span>}
          </div>
        </Card>
      </div>

      {loading ? (
        <div className="grid gap-4">
          {[0, 1].map((index) => <div key={index} className="h-28 animate-pulse rounded-card bg-line/60" />)}
        </div>
      ) : feedback.length === 0 ? (
        <Card>
          <EmptyState
            icon={MessageSquareText}
            title="No scan feedback"
            description="User feedback will appear here after it is saved by the AI service."
          />
        </Card>
      ) : (
        <div className="space-y-3">
          {feedback.map((item) => (
            <Card key={item.id} className="flex flex-wrap items-start gap-4 p-4">
              <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-cream text-forest-800">
                <Bot size={20} />
              </span>
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="font-semibold text-ink">{item.species}</p>
                  <Badge tone="info">{item.feedbackType}</Badge>
                  {item.confidence !== null && <Badge tone="neutral">AI {item.confidence}%</Badge>}
                  <span className="ml-auto text-xs text-ink-muted">
                    {new Date(item.reportedAt).toLocaleString()}
                  </span>
                </div>
                <p className="mt-1 text-[13px] text-ink-soft">
                  Scan {item.scanId.slice(0, 8)} · User {item.reporterRef}
                </p>
                {item.suggestedSpecies && (
                  <p className="mt-1 text-[13px] text-ink-soft">
                    Suggested species: <span className="font-medium">{item.suggestedSpecies}</span>
                  </p>
                )}
                {item.comment && <p className="mt-2 text-[13px] text-ink-muted">{item.comment}</p>}
              </div>
            </Card>
          ))}
        </div>
      )}

      <Card className="flex items-start gap-3 px-5 py-4">
        <Database size={18} className="mt-0.5 shrink-0 text-forest-700" />
        <p className="text-[13px] text-ink-muted">
          Feedback is read directly from the scan feedback table. Model retraining is not available through the current backend.
        </p>
      </Card>
    </div>
  );
}
