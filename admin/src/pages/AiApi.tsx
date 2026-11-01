import { Activity, ServerCog } from 'lucide-react';
import { useEffect, useState } from 'react';

import { driver } from '../api/drivers';
import { Badge } from '../components/ui/Badge';
import { Card } from '../components/ui/Card';
import type { ApiHealth } from '../types';

export function AiApi() {
  const [health, setHealth] = useState<ApiHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void driver.getApiHealth()
      .then((result) => {
        if (!cancelled) setHealth(result);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load service health.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const aiDetail = health?.services.ai?.detail;
  const aiInfo = aiDetail && typeof aiDetail === 'object'
    ? aiDetail as Record<string, unknown>
    : null;

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-ink">AI &amp; API</h2>
        <p className="mt-0.5 text-[13px] text-ink-muted">
          Live service status reported by the backend gateway.
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
          {error}
        </p>
      )}

      {loading ? (
        <p className="text-[13px] text-ink-muted">Loading service status…</p>
      ) : health ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {Object.entries(health.services).map(([name, service]) => (
              <Card key={name} className="flex items-start gap-3 px-5 py-4">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-cream text-forest-800">
                  {name === 'ai' ? <Activity size={18} /> : <ServerCog size={18} />}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="font-semibold capitalize text-ink">{name.replaceAll('_', ' ')}</h3>
                    <Badge tone={service.up ? 'ok' : 'danger'}>{service.up ? 'Online' : 'Offline'}</Badge>
                  </div>
                  <p className="mt-1 break-words text-xs text-ink-muted">
                    {typeof service.detail === 'string'
                      ? service.detail
                      : service.detail && typeof service.detail === 'object'
                        ? JSON.stringify(service.detail)
                        : String(service.detail)}
                  </p>
                </div>
              </Card>
            ))}
          </div>

          <Card className="px-5 py-5">
            <h3 className="text-[15px] font-semibold text-ink">AI provider status</h3>
            <p className="mt-1 text-[13px] text-ink-muted">
              Credentials are never returned to the admin client. Manage the provider key in the AI service environment.
            </p>
            <div className="mt-4 flex flex-wrap gap-3">
              <Badge tone={aiInfo?.onlineProviderConfigured === true ? 'ok' : 'warn'}>
                Provider {aiInfo?.onlineProviderConfigured === true ? 'configured' : 'not configured'}
              </Badge>
              {typeof aiInfo?.catalogCount === 'number' && (
                <Badge tone="info">{aiInfo.catalogCount.toLocaleString()} catalog entries</Badge>
              )}
              {typeof aiInfo?.onlineVectorCount === 'number' && (
                <Badge tone="info">{aiInfo.onlineVectorCount.toLocaleString()} indexed vectors</Badge>
              )}
            </div>
          </Card>
        </>
      ) : null}
    </div>
  );
}
