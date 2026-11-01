import { Activity, BarChart3 } from 'lucide-react';
import { useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import { driver } from '../api/drivers';
import { Badge } from '../components/ui/Badge';
import { Card, CardHeader } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { StatCard } from '../components/ui/StatCard';
import { Avatar } from '../components/ui/Avatar';
import type { DashboardData } from '../types';

export function Dashboard() {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void driver.getDashboard()
      .then((d) => {
        if (!cancelled) setData(d);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load dashboard.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  if (loading) {
    return (
      <div className="flex py-24 justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-[3px] border-line-strong border-t-forest-900" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
        {error ?? 'Dashboard data is unavailable.'}
      </p>
    );
  }

  const speciesTotal = data.species.reduce((sum, s) => sum + s.value, 0);

  return (
    <div className="space-y-6">
      {/* Page heading */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink">System Overview</h2>
          <p className="mt-0.5 text-[13px] text-ink-muted">
            Live data from Wildnote services · last 6 months
          </p>
        </div>
      </div>

      {/* Stat cards */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {data.stats.map((stat) => (
          <StatCard key={stat.key} stat={stat} />
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <CardHeader
            title="New Users"
            subtitle="Monthly registrations"
            action={<BarChart3 size={17} className="text-ink-muted" />}
          />
          <div className="h-64 px-3 pt-3 pb-4">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.newUsers} margin={{ top: 4, right: 12, left: -14, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#dde7cc" vertical={false} />
                <XAxis
                  dataKey="month"
                  tick={{ fontSize: 12, fill: '#7d8f7a' }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  tick={{ fontSize: 12, fill: '#7d8f7a' }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  cursor={{ fill: 'rgba(151, 191, 4, 0.12)' }}
                  contentStyle={{
                    borderRadius: 12,
                    border: '1px solid #dde7cc',
                    fontSize: 13,
                  }}
                />
                <Bar dataKey="users" fill="#97bf04" radius={[6, 6, 0, 0]} maxBarSize={42} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <CardHeader title="Species" subtitle={`Observations by group · ${speciesTotal.toLocaleString()}`} />
          <div className="h-64 px-3 pt-3 pb-4">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={data.species}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={52}
                  outerRadius={80}
                  paddingAngle={2}
                  strokeWidth={0}
                >
                  {data.species.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    borderRadius: 12,
                    border: '1px solid #dde7cc',
                    fontSize: 13,
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="space-y-1.5 border-t border-line px-5 py-3.5">
            {data.species.map((s) => (
              <div key={s.name} className="flex items-center gap-2 text-[13px]">
                <span className="h-2.5 w-2.5 rounded-full" style={{ background: s.color }} />
                <span className="text-ink-soft">{s.name}</span>
                <span className="ml-auto font-semibold text-ink">
                  {speciesTotal ? ((s.value / speciesTotal) * 100).toFixed(1) : '0.0'}%
                </span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* Recent activity */}
      <Card>
        <CardHeader
          title="Recent Activity"
          subtitle="Latest actions across the platform"
          action={<Activity size={17} className="text-ink-muted" />}
        />
        <div className="mt-2 overflow-x-auto">
          <table className="w-full min-w-[720px] text-left">
            <thead>
              <tr className="border-b border-line text-[12px] uppercase tracking-wide text-ink-muted">
                <th className="px-5 py-2.5 font-semibold">User</th>
                <th className="px-5 py-2.5 font-semibold">Action</th>
                <th className="px-5 py-2.5 font-semibold">Target</th>
                <th className="px-5 py-2.5 font-semibold">Time</th>
                <th className="px-5 py-2.5 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody>
              {data.activity.map((row) => (
                <tr key={row.id} className="border-b border-line/70 last:border-0 hover:bg-cream/60 transition-colors">
                  <td className="px-5 py-3">
                    <div className="flex items-center gap-3">
                      <Avatar name={row.user} size={30} />
                      <div>
                        <p className="text-[13.5px] font-semibold text-ink">{row.user}</p>
                        <p className="text-xs text-ink-muted">{row.email}</p>
                      </div>
                    </div>
                  </td>
                  <td className="px-5 py-3 text-[13.5px] text-ink-soft">{row.action}</td>
                  <td className="px-5 py-3 text-[13.5px] text-ink-soft">{row.target}</td>
                  <td className="px-5 py-3 text-[13px] text-ink-muted">{row.time}</td>
                  <td className="px-5 py-3">
                    <Badge tone={row.status}>{row.statusLabel}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {data.activity.length === 0 && (
          <EmptyState icon={Activity} title="No recent activity" />
        )}
      </Card>
    </div>
  );
}
