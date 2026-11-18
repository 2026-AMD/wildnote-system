import { Pencil, ShieldCheck } from 'lucide-react';
import { useEffect, useState } from 'react';

import { driver } from '../api/drivers';
import { RolePermissionsModal } from '../components/roles/RolePermissionsModal';
import { Avatar } from '../components/ui/Avatar';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { useCan } from '../rbac/permissions';
import { permissionLabel } from '../rbac/permissionLabels';
import { useAuthStore } from '../store/authStore';
import type { RoleSummary } from '../types';

// Permission chips get a deterministic tint so the same permission
// keeps the same color across roles.
const CHIP_TONES = [
  'bg-lime-100 text-forest-900',
  'bg-ok-bg text-ok',
  'bg-forest-900/8 text-forest-800',
  'bg-warn-bg text-warn',
];

function chipTone(permission: string): string {
  let hash = 0;
  for (let i = 0; i < permission.length; i++) hash = (hash * 31 + permission.charCodeAt(i)) % 997;
  return CHIP_TONES[hash % CHIP_TONES.length];
}

export function Roles() {
  const can = useCan();
  // Only Super Admin holds roles.manage — the button never renders otherwise
  // (the route itself is already guarded by the same permission).
  const canEdit = can('roles.manage');

  const [roles, setRoles] = useState<RoleSummary[]>([]);
  const [catalogue, setCatalogue] = useState<string[]>([]);
  const [audit, setAudit] = useState<{ id: string; actor: string; action: string; createdAt: string }[]>([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState<RoleSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    void Promise.all([
      driver.listRoles(),
      driver.getAdminAudit(),
      driver.listPermissionCatalog(),
    ])
      .then(([r, entries, permissions]) => {
        if (!cancelled) {
          setRoles(r);
          setAudit(entries);
          setCatalogue(permissions);
        }
      })
      .catch((err: unknown) => {
        if (!cancelled) setError(err instanceof Error ? err.message : 'Could not load roles.');
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function savePermissions(permissions: string[]) {
    if (!editing) return;
    try {
      const updated = await driver.updateRolePermissions(editing.id, permissions);
      setRoles((prev) => prev.map((r) => (r.id === updated.id ? updated : r)));
      setAudit(await driver.getAdminAudit());
      await useAuthStore.getState().refreshPermissions();
      setEditing(null);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not save role permissions.');
    }
  }

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-xl font-bold text-ink">Roles &amp; Permissions</h2>
        <p className="mt-0.5 text-[13px] text-ink-muted">
          What each role can do across Wildnote
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
          {error}
        </p>
      )}

      {loading ? (
        <div className="grid gap-4">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="h-24 animate-pulse rounded-card bg-line/60" />
          ))}
        </div>
      ) : roles.length === 0 ? (
        <Card>
          <EmptyState icon={ShieldCheck} title="No roles defined" />
        </Card>
      ) : (
        <div className="grid gap-4">
          {roles.map((role) => (
            <Card key={role.id} className="px-5 py-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <span className="mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-forest-900 text-lime-300">
                    <ShieldCheck size={19} />
                  </span>
                  <div>
                    <div className="flex items-center gap-2">
                      <h3 className="text-[15px] font-semibold text-ink">{role.name}</h3>
                      <span className="rounded-full bg-cream border border-line px-2 py-0.5 text-[11px] font-semibold text-ink-soft">
                        {role.users.toLocaleString()} users
                      </span>
                    </div>
                    <p className="mt-0.5 text-[13px] text-ink-muted">{role.description}</p>
                    {role.permissions.length === 0 ? (
                      <p className="mt-2.5 text-[12.5px] italic text-ink-muted">
                        No permissions granted yet.
                      </p>
                    ) : (
                      <div className="mt-2.5 flex flex-wrap gap-1.5">
                        {role.permissions.map((p) => (
                          <span
                            key={p}
                            className={`rounded-full px-2.5 py-1 text-[11.5px] font-medium ${chipTone(p)}`}
                          >
                            {permissionLabel(p)}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
                {canEdit && role.id !== 'super_admin' && role.id !== 'customer' ? (
                  <Button
                    variant="secondary"
                    size="sm"
                    icon={<Pencil size={14} />}
                    onClick={() => setEditing(role)}
                  >
                    Edit permissions
                  </Button>
                ) : role.id === 'super_admin' ? (
                  <span className="rounded-full bg-forest-900/10 px-3 py-1 text-[11.5px] font-semibold text-forest-900">
                    Full system access
                  </span>
                ) : role.id === 'customer' ? (
                  <span className="rounded-full bg-cream border border-line px-3 py-1 text-[11.5px] font-medium text-ink-muted">
                    Citizen app role
                  </span>
                ) : null}
              </div>
            </Card>
          ))}
        </div>
      )}

      {/* Recent activity strip */}
      <Card>
        <div className="px-5 pt-5 pb-1">
          <h3 className="text-[15px] font-semibold text-ink">Recent admin activity</h3>
          <p className="text-[13px] text-ink-muted mt-0.5">
            Changes recorded by the authentication service
          </p>
        </div>
        <div className="divide-y divide-line/70 px-5 py-2">
          {audit.map((row) => (
            <div key={row.id} className="flex items-center gap-3 py-3">
              <Avatar name={row.actor} size={30} />
              <div>
                <p className="text-[13.5px] font-semibold text-ink">{row.actor}</p>
                <p className="text-xs text-ink-muted">{row.action}</p>
              </div>
              <span className="ml-auto text-[12px] text-ink-muted">
                {new Date(row.createdAt).toLocaleString()}
              </span>
            </div>
          ))}
          {!loading && audit.length === 0 && (
            <p className="py-3 text-[13px] text-ink-muted">No recorded admin changes.</p>
          )}
        </div>
      </Card>

      {/* Permission editor — Super Admin only (canEdit gates the button) */}
      {editing && (
        <RolePermissionsModal
          role={editing}
          catalogue={catalogue}
          onClose={() => setEditing(null)}
          onSave={savePermissions}
        />
      )}
    </div>
  );
}
