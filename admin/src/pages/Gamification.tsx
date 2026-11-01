import {
  Calendar,
  CheckCircle2,
  Medal,
  Plus,
  Sparkles,
  Target,
  Trophy,
  Users,
} from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';

import { driver } from '../api/drivers';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { Input, Select, Textarea } from '../components/ui/Input';
import type { Challenge, ChallengeStatus, GameEvent, LeaderboardEntry } from '../types';

const STATUS_TONE: Record<ChallengeStatus, 'ok' | 'neutral' | 'warn'> = {
  active: 'ok',
  draft: 'warn',
  cancelled: 'neutral',
};

const SPECIES_OPTIONS = [
  { key: '', label: '🌐 Any Species (Bất kỳ loài nào)' },
  { key: 'grape', label: '🍇 Nho (Grape / Vitis vinifera)' },
  { key: 'lotus', label: '🪷 Hoa sen (Lotus / Nelumbo nucifera)' },
  { key: 'rose', label: '🌹 Hoa hồng (Rose / Rosa)' },
  { key: 'sunflower', label: '🌻 Hoa hướng dương (Sunflower / Helianthus annuus)' },
  { key: 'orchid', label: '🌸 Hoa lan (Orchid / Orchidaceae)' },
  { key: 'mango', label: '🥭 Cây xoài (Mango / Mangifera indica)' },
  { key: 'tiger', label: '🐅 Hổ (Tiger / Panthera tigris)' },
  { key: 'elephant', label: '🐘 Voi (Asian Elephant / Elephas maximus)' },
  { key: 'panda', label: '🐼 Gấu trúc (Giant Panda)' },
  { key: 'red_panda', label: '🦊 Gấu trúc đỏ (Red Panda)' },
  { key: 'monkey', label: '🐒 Voọc / Khỉ (Golden Monkey)' },
  { key: 'saola', label: '🦌 Sao la (Saola)' },
  { key: 'sea_turtle', label: '🐢 Rùa biển (Sea Turtle)' },
  { key: 'peacock', label: '🦚 Chim công (Peacock)' },
  { key: 'cobra', label: '🐍 Rắn hổ mang (King Cobra)' },
  { key: 'hornbill', label: '🦜 Chim hồng hoàng (Hornbill)' },
];

function toIsoDate(value: string): string {
  return new Date(`${value}T00:00:00`).toISOString();
}

function getTodayString(): string {
  return new Date().toISOString().slice(0, 10);
}

function getFutureDateString(daysAhead: number): string {
  const d = new Date();
  d.setDate(d.getDate() + daysAhead);
  return d.toISOString().slice(0, 10);
}

export function Gamification() {
  const [activeTab, setActiveTab] = useState<'challenges' | 'leaderboard' | 'events'>('challenges');

  // Challenges state
  const [challenges, setChallenges] = useState<Challenge[]>([]);
  const [cTitle, setCTitle] = useState('');
  const [cDescription, setCDescription] = useState('');
  const [cTargetSpeciesKey, setCTargetSpeciesKey] = useState('');
  const [cRewardXp, setCRewardXp] = useState(150);
  const [cStartsAt, setCStartsAt] = useState(getTodayString());
  const [cEndsAt, setCEndsAt] = useState(getFutureDateString(30));
  const [cStatus, setCStatus] = useState<ChallengeStatus>('active');
  const [savingChallenge, setSavingChallenge] = useState(false);

  // Events state
  const [events, setEvents] = useState<GameEvent[]>([]);
  const [eTitle, setETitle] = useState('');
  const [eDescription, setEDescription] = useState('');
  const [eLocation, setELocation] = useState('');
  const [eStartsAt, setEStartsAt] = useState(getTodayString());
  const [eEndsAt, setEEndsAt] = useState(getFutureDateString(14));
  const [eStatus, setEStatus] = useState<GameEvent['status']>('active');
  const [savingEvent, setSavingEvent] = useState(false);

  // Leaderboard state
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([]);

  // Common UI state
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    void Promise.allSettled([
      driver.listChallenges(),
      driver.listEvents(),
      driver.listLeaderboard(),
    ])
      .then(([challengesRes, eventsRes, leadersRes]) => {
        if (cancelled) return;
        if (challengesRes.status === 'fulfilled') {
          setChallenges(challengesRes.value);
        }
        if (eventsRes.status === 'fulfilled') {
          setEvents(eventsRes.value);
        }
        if (leadersRes.status === 'fulfilled') {
          setLeaderboard(leadersRes.value);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load gamification data.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleCreateChallenge(e: FormEvent) {
    e.preventDefault();
    setSavingChallenge(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const created = await driver.createChallenge({
        title: cTitle.trim(),
        description: cDescription.trim() || null,
        rewardXp: cRewardXp,
        startsAt: toIsoDate(cStartsAt),
        endsAt: toIsoDate(cEndsAt),
        status: cStatus,
        targetSpeciesKey: cTargetSpeciesKey || null,
      });
      setChallenges((prev) => [created, ...prev]);
      setCTitle('');
      setCDescription('');
      setCTargetSpeciesKey('');
      setCRewardXp(150);
      setSuccessMsg(`Thử thách "${created.title}" đã được tạo thành công!`);
      setTimeout(() => setSuccessMsg(null), 4000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save the challenge.');
    } finally {
      setSavingChallenge(false);
    }
  }

  async function handleCreateEvent(e: FormEvent) {
    e.preventDefault();
    setSavingEvent(true);
    setError(null);
    setSuccessMsg(null);
    try {
      const created = await driver.createEvent({
        title: eTitle.trim(),
        description: eDescription.trim() || null,
        locationLabel: eLocation.trim() || null,
        startsAt: toIsoDate(eStartsAt),
        endsAt: eEndsAt ? toIsoDate(eEndsAt) : null,
        status: eStatus,
      });
      setEvents((prev) => [created, ...prev]);
      setETitle('');
      setEDescription('');
      setELocation('');
      setSuccessMsg(`Sự kiện "${created.title}" đã được tạo thành công!`);
      setTimeout(() => setSuccessMsg(null), 4000);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save event.');
    } finally {
      setSavingEvent(false);
    }
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-ink">Gamification &amp; Challenges</h2>
          <p className="mt-0.5 text-[13px] text-ink-muted">
            Quản lý thử thách cộng đồng (Challenges), quét nhận thưởng XP, sự kiện và bảng xếp hạng.
          </p>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-line pb-3">
        <button
          type="button"
          onClick={() => setActiveTab('challenges')}
          className={`flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
            activeTab === 'challenges'
              ? 'bg-forest-900 text-white shadow-sm'
              : 'bg-white text-ink-muted hover:bg-forest-50 hover:text-ink'
          }`}
        >
          <Target size={16} /> Thử thách &amp; Quét ảnh ({challenges.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('leaderboard')}
          className={`flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
            activeTab === 'leaderboard'
              ? 'bg-forest-900 text-white shadow-sm'
              : 'bg-white text-ink-muted hover:bg-forest-50 hover:text-ink'
          }`}
        >
          <Trophy size={16} /> Bảng xếp hạng XP ({leaderboard.length})
        </button>
        <button
          type="button"
          onClick={() => setActiveTab('events')}
          className={`flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition ${
            activeTab === 'events'
              ? 'bg-forest-900 text-white shadow-sm'
              : 'bg-white text-ink-muted hover:bg-forest-50 hover:text-ink'
          }`}
        >
          <Calendar size={16} /> Sự kiện cộng đồng ({events.length})
        </button>
      </div>

      {/* Notifications */}
      {error && (
        <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
          {error}
        </p>
      )}
      {successMsg && (
        <p className="flex items-center gap-2 rounded-xl bg-lime-50 px-4 py-3 text-[13px] text-forest-900 font-medium">
          <CheckCircle2 size={16} className="text-forest-700" />
          {successMsg}
        </p>
      )}

      {/* TAB 1: CHALLENGES */}
      {activeTab === 'challenges' && (
        <div className="space-y-6">
          <form onSubmit={(e) => void handleCreateChallenge(e)} className="grid gap-4 xl:grid-cols-3">
            <Card className="space-y-4 px-5 py-5 xl:col-span-2">
              <h3 className="flex items-center gap-2 text-[15px] font-semibold text-ink">
                <Target size={17} className="text-forest-700" /> Tạo thử thách mới (New Challenge)
              </h3>
              <Input
                label="Tiêu đề thử thách (Challenge Title)"
                placeholder="VD: Thử thách truy tìm Cây Nho Tím..."
                value={cTitle}
                onChange={(e) => setCTitle(e.target.value)}
                required
                maxLength={200}
              />
              <Textarea
                label="Mô tả thử thách (Description)"
                placeholder="Mô tả chi tiết nội dung, hướng dẫn người dùng quét loài này để nhận thưởng..."
                value={cDescription}
                onChange={(e) => setCDescription(e.target.value)}
              />
              <div className="grid gap-4 sm:grid-cols-2">
                <Select
                  label="🎯 Loài cần quét (Target Species)"
                  value={cTargetSpeciesKey}
                  onChange={(e) => setCTargetSpeciesKey(e.target.value)}
                >
                  {SPECIES_OPTIONS.map((opt) => (
                    <option key={opt.key} value={opt.key}>
                      {opt.label}
                    </option>
                  ))}
                </Select>
                <Input
                  label="Điểm thưởng (Reward XP)"
                  type="number"
                  min={10}
                  max={10000}
                  value={cRewardXp}
                  onChange={(e) => setCRewardXp(Number(e.target.value))}
                  required
                />
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <Select
                  label="Trạng thái"
                  value={cStatus}
                  onChange={(e) => setCStatus(e.target.value as ChallengeStatus)}
                >
                  <option value="active">Active (Kích hoạt ngay)</option>
                  <option value="draft">Draft (Bản nháp)</option>
                  <option value="cancelled">Cancelled (Hủy bỏ)</option>
                </Select>
                <Input
                  label="Ngày bắt đầu"
                  type="date"
                  value={cStartsAt}
                  onChange={(e) => setCStartsAt(e.target.value)}
                  required
                />
                <Input
                  label="Ngày kết thúc"
                  type="date"
                  value={cEndsAt}
                  onChange={(e) => setCEndsAt(e.target.value)}
                  required
                />
              </div>
              <Button type="submit" loading={savingChallenge} icon={<Plus size={15} />}>
                Lưu và phát hành thử thách
              </Button>
            </Card>

            <div className="space-y-4">
              <Card className="px-5 py-5">
                <h3 className="text-[15px] font-semibold text-ink">Cơ chế Gamification Scan</h3>
                <p className="mt-2 text-[13px] leading-relaxed text-ink-muted">
                  Khi client ấn <strong>&quot;Tham gia &amp; Quét&quot;</strong>, ứng dụng sẽ mở ngay camera scan. Sau khi hệ thống AI nhận diện đúng loài mục tiêu đã chỉ định, người dùng sẽ tự động nhận số điểm XP thưởng tương ứng.
                </p>
                <div className="mt-4 border-t border-line pt-3 flex items-center justify-between">
                  <span className="text-[13px] text-ink-muted">Tổng số thử thách:</span>
                  <span className="text-xl font-bold text-forest-900">{challenges.length}</span>
                </div>
                <div className="mt-2 flex items-center justify-between">
                  <span className="text-[13px] text-ink-muted">Thử thách đang Active:</span>
                  <span className="text-xl font-bold text-forest-700">
                    {challenges.filter((c) => c.status === 'active').length}
                  </span>
                </div>
              </Card>
            </div>
          </form>

          {/* Challenge List Table */}
          <Card className="overflow-hidden">
            <div className="px-5 py-4 border-b border-line flex items-center justify-between">
              <h3 className="text-[15px] font-semibold text-ink">Danh sách thử thách hiện tại</h3>
              <span className="text-xs text-ink-muted">{challenges.length} thử thách</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full min-w-[700px] text-left">
                <thead>
                  <tr className="border-b border-line text-[12px] uppercase tracking-wide text-ink-muted">
                    <th className="px-5 py-3 font-semibold">Thử thách</th>
                    <th className="px-5 py-3 font-semibold">Mục tiêu quét</th>
                    <th className="px-5 py-3 font-semibold">Thưởng XP</th>
                    <th className="px-5 py-3 font-semibold">Người tham gia</th>
                    <th className="px-5 py-3 font-semibold">Thời hạn</th>
                    <th className="px-5 py-3 font-semibold">Trạng thái</th>
                  </tr>
                </thead>
                <tbody>
                  {loading ? (
                    <tr>
                      <td colSpan={6} className="px-5 py-8 text-center text-[13px] text-ink-muted">
                        Đang tải danh sách thử thách...
                      </td>
                    </tr>
                  ) : challenges.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-5 py-8 text-center text-[13px] text-ink-muted">
                        Chưa có thử thách nào trong hệ thống.
                      </td>
                    </tr>
                  ) : (
                    challenges.map((challenge) => (
                      <tr key={challenge.id} className="border-b border-line/70 last:border-0 hover:bg-forest-50/30">
                        <td className="px-5 py-3.5">
                          <p className="text-[13.5px] font-semibold text-ink">{challenge.title}</p>
                          <p className="mt-0.5 max-w-md truncate text-xs text-ink-muted">
                            {challenge.description || 'Không có mô tả'}
                          </p>
                        </td>
                        <td className="px-5 py-3.5">
                          {challenge.targetSpeciesKey ? (
                            <span className="inline-flex items-center gap-1 rounded-full bg-lime-100 px-2.5 py-0.5 text-xs font-semibold text-forest-800">
                              🎯 {challenge.targetSpeciesKey}
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-ink-muted">
                              🌐 Bất kỳ
                            </span>
                          )}
                        </td>
                        <td className="px-5 py-3.5 text-[13px] font-semibold text-forest-700">
                          +{challenge.rewardXp} XP
                        </td>
                        <td className="px-5 py-3.5 text-[13px] text-ink">
                          <Users size={14} className="mr-1 inline text-ink-muted" />
                          {challenge.participants.toLocaleString()}
                        </td>
                        <td className="px-5 py-3.5 text-[12.5px] text-ink-muted">
                          <Calendar size={13} className="mr-1 inline text-ink-muted" />
                          {new Date(challenge.startsAt).toLocaleDateString()} –{' '}
                          {new Date(challenge.endsAt).toLocaleDateString()}
                        </td>
                        <td className="px-5 py-3.5">
                          <Badge tone={STATUS_TONE[challenge.status]}>{challenge.status}</Badge>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      )}

      {/* TAB 2: LEADERBOARD */}
      {activeTab === 'leaderboard' && (
        <div className="grid gap-6 xl:grid-cols-3">
          <Card className="px-5 py-5 xl:col-span-2">
            <h3 className="flex items-center gap-2 text-[15px] font-semibold text-ink">
              <Trophy size={17} className="text-forest-700" /> Bảng xếp hạng cộng đồng (Leaderboard)
            </h3>
            <p className="mt-0.5 text-[13px] text-ink-muted">
              Xếp hạng thành viên theo tổng điểm kinh nghiệm (XP) tích lũy từ việc quét mẫu và hoàn thành thử thách.
            </p>

            {loading ? (
              <p className="mt-4 text-[13px] text-ink-muted">Đang tải bảng xếp hạng...</p>
            ) : leaderboard.length === 0 ? (
              <p className="mt-4 text-[13px] text-ink-muted">Chưa có bản ghi điểm XP nào.</p>
            ) : (
              <ol className="mt-5 divide-y divide-line/70">
                {leaderboard.map((entry) => (
                  <li key={entry.user_id} className="flex items-center gap-4 py-3">
                    <span
                      className={`flex h-8 w-8 items-center justify-center rounded-full text-xs font-bold ${
                        entry.rank === 1
                          ? 'bg-amber-400 text-forest-950 shadow-sm'
                          : entry.rank === 2
                          ? 'bg-slate-300 text-forest-950'
                          : entry.rank === 3
                          ? 'bg-amber-600 text-white'
                          : 'bg-forest-50 text-forest-900 font-semibold'
                      }`}
                    >
                      {entry.rank <= 3 ? <Medal size={14} /> : `#${entry.rank}`}
                    </span>
                    <span className="flex-1 truncate text-[14px] font-medium text-ink">
                      {entry.display_name}
                    </span>
                    <span className="flex items-center gap-1 rounded-full bg-lime-100 px-3 py-1 text-xs font-bold text-forest-800">
                      <Sparkles size={12} /> {entry.total_xp.toLocaleString()} XP
                    </span>
                  </li>
                ))}
              </ol>
            )}
          </Card>

          <Card className="h-fit px-5 py-5">
            <h3 className="text-[15px] font-semibold text-ink">Cơ chế tích lũy XP</h3>
            <ul className="mt-3 space-y-2.5 text-[13px] text-ink-muted">
              <li className="flex items-start gap-2">
                <span className="font-bold text-forest-700">•</span>
                Quét AI và nhận diện thành công loài mới: +20 XP
              </li>
              <li className="flex items-start gap-2">
                <span className="font-bold text-forest-700">•</span>
                Đăng bài quan sát thiên nhiên vào cộng đồng: +10 XP
              </li>
              <li className="flex items-start gap-2">
                <span className="font-bold text-forest-700">•</span>
                Tham gia và hoàn thành thử thách bảo tồn: +50 đến +500 XP
              </li>
            </ul>
          </Card>
        </div>
      )}

      {/* TAB 3: EVENTS */}
      {activeTab === 'events' && (
        <div className="space-y-6">
          <form onSubmit={(e) => void handleCreateEvent(e)} className="grid gap-4 xl:grid-cols-3">
            <Card className="space-y-4 px-5 py-5 xl:col-span-2">
              <h3 className="flex items-center gap-2 text-[15px] font-semibold text-ink">
                <Plus size={17} className="text-forest-700" /> Tạo sự kiện bảo tồn (Community Event)
              </h3>
              <Input
                label="Tên sự kiện"
                placeholder="VD: Ngày hội trồng cây bảo tồn thiên nhiên..."
                value={eTitle}
                onChange={(e) => setETitle(e.target.value)}
                required
                maxLength={200}
              />
              <Textarea
                label="Mô tả sự kiện"
                placeholder="Thông tin chi tiết về sự kiện..."
                value={eDescription}
                onChange={(e) => setEDescription(e.target.value)}
              />
              <Input
                label="Địa điểm tổ chức"
                placeholder="VD: Vườn Quốc gia Cúc Phương..."
                value={eLocation}
                onChange={(e) => setELocation(e.target.value)}
                maxLength={255}
              />
              <div className="grid gap-4 sm:grid-cols-3">
                <Input
                  label="Ngày bắt đầu"
                  type="date"
                  value={eStartsAt}
                  onChange={(e) => setEStartsAt(e.target.value)}
                  required
                />
                <Input
                  label="Ngày kết thúc"
                  type="date"
                  value={eEndsAt}
                  onChange={(e) => setEEndsAt(e.target.value)}
                />
                <Select
                  label="Trạng thái"
                  value={eStatus}
                  onChange={(e) => setEStatus(e.target.value as GameEvent['status'])}
                >
                  <option value="active">Active</option>
                  <option value="draft">Draft</option>
                  <option value="cancelled">Cancelled</option>
                </Select>
              </div>
              <Button type="submit" loading={savingEvent} icon={<Plus size={15} />}>
                Lưu sự kiện
              </Button>
            </Card>

            <Card className="h-fit px-5 py-5">
              <h3 className="text-[15px] font-semibold text-ink">Tổng quan sự kiện</h3>
              <p className="mt-1 text-[13px] text-ink-muted">
                Các sự kiện cộng đồng được đồng bộ trực tiếp với ứng dụng di động Wildnote.
              </p>
              <p className="mt-4 text-3xl font-bold text-forest-900">{events.length}</p>
              <p className="text-[13px] text-ink-muted">Sự kiện đã lên lịch</p>
            </Card>
          </form>

          {/* Events List */}
          <Card className="px-5 py-5">
            <h3 className="mb-3 text-[15px] font-semibold text-ink">Danh sách sự kiện cộng đồng</h3>
            {loading ? (
              <p className="text-[13px] text-ink-muted">Đang tải...</p>
            ) : events.length === 0 ? (
              <p className="text-[13px] text-ink-muted">Chưa có sự kiện nào.</p>
            ) : (
              <ul className="divide-y divide-line/70">
                {events.map((event) => (
                  <li key={event.id} className="flex flex-wrap items-center gap-3 py-3">
                    <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-lime-100 text-forest-800">
                      <Calendar size={16} />
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-[13.5px] font-semibold text-ink">{event.title}</p>
                      <p className="truncate text-xs text-ink-muted">{event.description || 'Không có mô tả'}</p>
                      {event.locationLabel && (
                        <p className="text-xs text-ink-muted">📍 {event.locationLabel}</p>
                      )}
                    </div>
                    <Badge tone={STATUS_TONE[event.status]}>{event.status}</Badge>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
