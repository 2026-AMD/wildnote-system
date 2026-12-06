import { Ban, CheckCircle2, Mail, Pencil, ShieldCheck, X } from 'lucide-react';
import { useState } from 'react';

import { driver } from '../../api/drivers';
import { Avatar } from '../ui/Avatar';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import type { AdminUser } from '../../types';
import { ROLE_BADGE_TONE, ROLE_LABELS } from '../../types';

interface UserDetailPanelProps {
  user: AdminUser;
  /** users.ban — hide activate/deactivate without it (RBAC). */
  canBan: boolean;
  /** users.manage — hide the edit action without it (RBAC). */
  canManage: boolean;
  isSelf?: boolean;
  onClose: () => void;
  onEdit: () => void;
  onChanged: (user: AdminUser) => void;
}

export function UserDetailPanel({
  user,
  canBan,
  canManage,
  isSelf = false,
  onClose,
  onEdit,
  onChanged,
}: UserDetailPanelProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function toggleActive() {
    setBusy(true);
    setError(null);
    try {
      const updated = user.isActive
        ? await (driver.deactivateUser(user.id).then(() => ({ ...user, isActive: false })))
        : await (driver.activateUser(user.id).then(() => ({ ...user, isActive: true })));
      onChanged(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update account status.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 z-40 bg-forest-950/30 backdrop-blur-[1px]"
        onClick={onClose}
      />

      {/* Panel */}
      <aside className="fixed inset-y-0 right-0 z-50 w-full max-w-sm border-l border-line bg-panel shadow-pop overflow-y-auto">
        <div className="flex items-center justify-between border-b border-line px-5 py-4">
          <h3 className="text-[15px] font-semibold text-ink">User Detail</h3>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-ink-muted hover:bg-cream hover:text-ink transition-colors"
            aria-label="Close"
          >
            <X size={18} />
          </button>
        </div>

        <div className="px-5 py-5 space-y-5">
          {/* Identity */}
          <div className="flex flex-col items-center text-center">
            <Avatar name={user.displayName} src={user.avatarUrl} size={72} />
            <h4 className="mt-3 text-lg font-bold text-ink">{user.displayName}</h4>
            <p className="text-[13px] text-ink-muted">{user.email}</p>
            {user.username && <p className="text-[13px] text-ink-muted">Username: {user.username}</p>}
            <div className="mt-2.5 flex items-center gap-2">
              <Badge tone={ROLE_BADGE_TONE[user.role]}>
                <ShieldCheck size={12} /> {ROLE_LABELS[user.role]}
              </Badge>
              {user.isActive ? (
                <Badge tone="ok">
                  <CheckCircle2 size={12} /> Active
                </Badge>
              ) : (
                <Badge tone="danger">
                  <Ban size={12} /> Suspended
                </Badge>
              )}
              {user.emailVerified ? (
                <Badge tone="info">Verified</Badge>
              ) : (
                <Badge tone="warn">Unverified</Badge>
              )}
            </div>
          </div>

          {/* Info rows */}
          <div className="space-y-3">
            <InfoRow icon={<Mail size={15} />} label="Email verified" value={user.emailVerified ? 'Yes' : 'No'} />
            <InfoRow
              icon={<CheckCircle2 size={15} />}
              label="Joined"
              value={new Date(user.createdAt).toLocaleDateString('en-GB', {
                day: '2-digit',
                month: 'long',
                year: 'numeric',
              })}
            />
            <InfoRow
              icon={<ShieldCheck size={15} />}
              label="Last updated"
              value={new Date(user.updatedAt).toLocaleDateString('en-GB', {
                day: '2-digit',
                month: 'long',
                year: 'numeric',
              })}
            />
          </div>

          {/* Actions */}
          {(canManage || (canBan && !isSelf)) && (
            <div className="space-y-2 border-t border-line pt-4">
              {canManage && (
                <Button
                  variant="secondary"
                  className="w-full"
                  icon={<Pencil size={15} />}
                  onClick={onEdit}
                >
                  Edit account
                </Button>
              )}
              {error && (
                <p role="alert" className="rounded-xl bg-danger-bg px-3.5 py-2.5 text-[13px] text-danger">
                  {error}
                </p>
              )}
              {canBan && !isSelf && (
                <Button
                  variant={user.isActive ? 'danger' : 'primary'}
                  className="w-full"
                  loading={busy}
                  icon={user.isActive ? <Ban size={15} /> : <CheckCircle2 size={15} />}
                  onClick={() => void toggleActive()}
                >
                  {user.isActive ? 'Suspend account' : 'Reactivate account'}
                </Button>
              )}
            </div>
          )}
        </div>
      </aside>
    </>
  );
}

function InfoRow({
  icon,
  label,
  value,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-line px-3.5 py-2.5">
      <span className="text-forest-700">{icon}</span>
      <span className="text-[13px] text-ink-muted">{label}</span>
      <span className="ml-auto text-[13px] font-semibold text-ink">{value}</span>
    </div>
  );
}
