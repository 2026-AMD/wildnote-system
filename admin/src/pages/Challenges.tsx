import { Calendar, Plus, Target, Users } from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';

import { driver } from '../api/drivers';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Input, Select, Textarea } from '../components/ui/Input';
import type { Challenge, ChallengeStatus } from '../types';

const STATUS_TONE: Record<ChallengeStatus, 'ok' | 'neutral' | 'warn'> = {
  active: 'ok',
  draft: 'warn',
  cancelled: 'neutral',
};

function toIsoDate(value: string): string {
  return new Date(`${value}T00:00:00`).toISOString();
}

export function Challenges() {
  const [challenges, setChallenges] = useState<Challenge[]>([]);
  const [loading, setLoading] = useState(true);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [rewardXp, setRewardXp] = useState(200);
  const [startsAt, setStartsAt] = useState('');
  const [endsAt, setEndsAt] = useState('');
  const [status, setStatus] = useState<ChallengeStatus>('draft');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void driver.listChallenges()
      .then((items) => {
        if (!cancelled) setChallenges(items);
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load challenges.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function onCreate(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const created = await driver.createChallenge({
        title: title.trim(),
        description: description.trim() || null,
        rewardXp,
        startsAt: toIsoDate(startsAt),
        endsAt: toIsoDate(endsAt),
        status,
      });
      setChallenges((previous) => [created, ...previous]);
      setTitle('');
      setDescription('');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the challenge.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-ink">Challenges</h2>
        <p className="mt-0.5 text-[13px] text-ink-muted">
          Create and track conservation challenges stored in Wildnote.
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
          {error}
        </p>
      )}

      <form onSubmit={(e) => void onCreate(e)} className="grid gap-4 xl:grid-cols-3">
        <Card className="space-y-4 px-5 py-5 xl:col-span-2">
          <h3 className="flex items-center gap-2 text-[15px] font-semibold text-ink">
            <Target size={17} className="text-forest-700" /> New challenge
          </h3>
          <Input
            label="Title"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            required
            maxLength={200}
          />
          <Textarea
            label="Description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Reward XP"
              type="number"
              min={0}
              max={100000}
              value={rewardXp}
              onChange={(e) => setRewardXp(Number(e.target.value))}
              required
            />
            <Select
              label="Status"
              value={status}
              onChange={(e) => setStatus(e.target.value as ChallengeStatus)}
            >
              <option value="draft">Draft</option>
              <option value="active">Active</option>
              <option value="cancelled">Cancelled</option>
            </Select>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <Input
              label="Start date"
              type="date"
              value={startsAt}
              onChange={(e) => setStartsAt(e.target.value)}
              required
            />
            <Input
              label="End date"
              type="date"
              value={endsAt}
              onChange={(e) => setEndsAt(e.target.value)}
              required
            />
          </div>
          <Button type="submit" loading={saving} icon={<Plus size={15} />}>
            Save challenge
          </Button>
        </Card>

        <Card className="h-fit px-5 py-5">
          <h3 className="text-[15px] font-semibold text-ink">Database-backed records</h3>
          <p className="mt-1 text-[13px] text-ink-muted">
            Participant totals and status come from the community database.
          </p>
          <p className="mt-5 text-3xl font-bold text-forest-900">{challenges.length}</p>
          <p className="text-[13px] text-ink-muted">Challenges loaded</p>
        </Card>
      </form>

      <Card className="overflow-hidden">
        <div className="px-5 py-4">
          <h3 className="text-[15px] font-semibold text-ink">All challenges</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[680px] text-left">
            <thead>
              <tr className="border-b border-line text-[12px] uppercase tracking-wide text-ink-muted">
                <th className="px-5 py-3 font-semibold">Challenge</th>
                <th className="px-5 py-3 font-semibold">Reward</th>
                <th className="px-5 py-3 font-semibold">Participants</th>
                <th className="px-5 py-3 font-semibold">Schedule</th>
                <th className="px-5 py-3 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={5} className="px-5 py-8 text-center text-[13px] text-ink-muted">Loading…</td></tr>
              ) : challenges.length === 0 ? (
                <tr><td colSpan={5} className="px-5 py-8 text-center text-[13px] text-ink-muted">No challenges in the database.</td></tr>
              ) : challenges.map((challenge) => (
                <tr key={challenge.id} className="border-b border-line/70 last:border-0">
                  <td className="px-5 py-3.5">
                    <p className="text-[13.5px] font-semibold text-ink">{challenge.title}</p>
                    <p className="mt-0.5 max-w-md truncate text-xs text-ink-muted">{challenge.description}</p>
                  </td>
                  <td className="px-5 py-3.5 text-[13px] text-ink">{challenge.rewardXp} XP</td>
                  <td className="px-5 py-3.5 text-[13px] text-ink">
                    <Users size={14} className="mr-1 inline" />{challenge.participants.toLocaleString()}
                  </td>
                  <td className="px-5 py-3.5 text-[13px] text-ink-muted">
                    <Calendar size={13} className="mr-1 inline" />
                    {new Date(challenge.startsAt).toLocaleDateString()} – {new Date(challenge.endsAt).toLocaleDateString()}
                  </td>
                  <td className="px-5 py-3.5">
                    <Badge tone={STATUS_TONE[challenge.status]}>{challenge.status}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
