import {
  Ban,
  CheckCircle2,
  ChevronDown,
  Eye,
  Pencil,
  Plus,
  Search,
  ShieldCheck,
  Trash2,
} from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';

import { driver } from '../api/drivers';
import { Avatar } from '../components/ui/Avatar';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { Pagination } from '../components/ui/Pagination';
import { UserDetailPanel } from '../components/users/UserDetailPanel';
import { UserFormModal } from '../components/users/UserFormModal';
import { useCan } from '../rbac/permissions';
import { useAuthStore } from '../store/authStore';
import type { AdminUser, RoleCode } from '../types';
import { ROLE_BADGE_TONE, ROLE_LABELS } from '../types';

const PAGE_SIZE = 8;

export function Users() {
  const can = useCan();
  // RBAC (Section C): Community Manager may view + suspend only —
  // create/edit accounts and the database wipe stay Super Admin-only.
  const canManage = can('users.manage');
  const canBan = can('users.ban');
  const canDelete = can('roles.manage');
  const currentUser = useAuthStore((state) => state.user);
  const currentUserId = currentUser?.id;
  const canCreateAdmin = currentUser?.role === 'SUPER_ADMIN';

  const [query, setQuery] = useState('');
  const [activeFilter, setActiveFilter] = useState<boolean | null>(null);
  const [roleFilter, setRoleFilter] = useState<RoleCode | null>(null);
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState<AdminUser[]>([]);
  const [total, setTotal] = useState<number | undefined>(undefined);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<AdminUser | null>(null);
  const [deletingId, setDeletingId] = useState<string | null>(null);
  const [suspendingId, setSuspendingId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await driver.listUsers({
        q: query,
        active: activeFilter,
        role: roleFilter,
        offset,
        limit: PAGE_SIZE,
      });
      setItems(result.items);
      setTotal(result.total);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load users.');
    } finally {
      setLoading(false);
    }
  }, [query, activeFilter, roleFilter, offset]);

  useEffect(() => {
    const t = setTimeout(() => void load(), 250);
    return () => clearTimeout(t);
  }, [load]);

  // Reset to first page when search/filter changes
  useEffect(() => {
    setOffset(0);
  }, [query, activeFilter, roleFilter]);

  function openAdd() {
    setEditing(null);
    setFormOpen(true);
  }

  function openEdit(user: AdminUser) {
    setEditing(user);
    setFormOpen(true);
  }

  async function onSaved(updated: AdminUser) {
    setItems((prev) => prev.map((u) => (u.id === updated.id ? updated : u)));
    if (editing === null) {
      // New user added — refresh list to show it at the top
      await load();
    }
    // Keep the detail panel in sync
    if (selectedId === updated.id) setSelectedId(null);
  }

  async function deleteAccount(user: AdminUser) {
    if (user.id === currentUserId) return;
    if (!window.confirm(`Permanently delete ${user.displayName} (${user.email})? This cannot be undone.`)) return;
    setDeletingId(user.id);
    setError(null);
    try {
      await driver.deleteUser(user.id);
      setItems((prev) => prev.filter((item) => item.id !== user.id));
      setTotal((prev) => prev === undefined ? prev : Math.max(0, prev - 1));
      setSelectedId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not delete the account.');
    } finally {
      setDeletingId(null);
    }
  }

  async function toggleSuspend(user: AdminUser) {
    if (user.id === currentUserId) return;
    const message = user.isActive
      ? `Suspend ${user.displayName} (${user.email})? All active sessions will be signed out immediately.`
      : `Reactivate ${user.displayName} (${user.email})?`;
    if (!window.confirm(message)) return;
    setSuspendingId(user.id);
    setError(null);
    try {
      if (user.isActive) {
        await driver.deactivateUser(user.id);
      } else {
        await driver.activateUser(user.id);
      }
      setItems((prev) =>
        prev.map((item) => (item.id === user.id ? { ...item, isActive: !user.isActive } : item)),
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update account status.');
    } finally {
      setSuspendingId(null);
    }
  }

  const selected = items.find((u) => u.id === selectedId) ?? null;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-xl font-bold text-ink">User Management</h2>
          <p className="mt-0.5 text-[13px] text-ink-muted">
            Search, review and manage every Wildnote account
          </p>
        </div>
        <div className="flex items-center gap-2">
          {canCreateAdmin && (
            <Button icon={<Plus size={16} />} onClick={openAdd}>
              Add user
            </Button>
          )}
        </div>
      </div>

      {error && (
        <p role="alert" className="rounded-xl bg-danger-bg px-4 py-3 text-[13px] text-danger">
          {error}
        </p>
      )}

      {/* Toolbar */}
      <Card className="flex flex-wrap items-center gap-3 px-4 py-3">
        <div className="relative flex-1 min-w-52">
          <Search
            size={15}
            className="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-ink-muted"
          />
          <input
            type="search"
            placeholder="Search by name or email…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="h-9 w-full rounded-xl border border-line-strong bg-cream pl-9 pr-3 text-[13px] text-ink placeholder:text-ink-muted focus:outline-none focus:ring-2 focus:ring-forest-900/20"
          />
        </div>
        <div className="flex items-center gap-1 rounded-xl border border-line-strong bg-cream p-1">
          {(
            [
              { label: 'All', value: null },
              { label: 'Active', value: true },
              { label: 'Suspended', value: false },
            ] as const
          ).map(({ label, value }) => (
            <button
              key={label}
              onClick={() => setActiveFilter(value)}
              className={`rounded-lg px-3 py-1.5 text-[13px] font-medium transition-colors ${
                activeFilter === value
                  ? 'bg-forest-900 text-white'
                  : 'text-ink-soft hover:text-ink'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
        {/* Role quick-filter */}
        <div className="relative">
          <ShieldCheck
            size={14}
            className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 text-ink-muted"
          />
          <select
            aria-label="Filter by role"
            value={roleFilter ?? ''}
            onChange={(e) => setRoleFilter((e.target.value || null) as RoleCode | null)}
            className="h-9 appearance-none rounded-xl border border-line-strong bg-cream pl-8 pr-7 text-[13px] text-ink focus:outline-none focus:ring-2 focus:ring-forest-900/20 cursor-pointer"
          >
            <option value="">All roles</option>
            {(Object.keys(ROLE_LABELS) as RoleCode[]).map((code) => (
              <option key={code} value={code}>
                {ROLE_LABELS[code]}
              </option>
            ))}
          </select>
          <ChevronDown
            size={13}
            className="pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2 text-ink-muted"
          />
        </div>
      </Card>

      {/* Table */}
      <Card className="overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[760px] text-left">
            <thead>
              <tr className="border-b border-line text-[12px] uppercase tracking-wide text-ink-muted">
                <th className="px-5 py-3 font-semibold">User</th>
                <th className="px-5 py-3 font-semibold">Role</th>
                <th className="px-5 py-3 font-semibold">Status</th>
                <th className="px-5 py-3 font-semibold">Joined</th>
                <th className="px-5 py-3 font-semibold text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                Array.from({ length: 5 }).map((_, i) => (
                  <tr key={i} className="border-b border-line/70">
                    <td className="px-5 py-3.5" colSpan={5}>
                      <div className="h-6 animate-pulse rounded bg-line/60" />
                    </td>
                  </tr>
                ))
              ) : items.length === 0 ? (
                <tr>
                  <td colSpan={5}>
                    <EmptyState
                      icon={Search}
                      title="No users found"
                      description="Try a different search term or clear the filters."
                    />
                  </td>
                </tr>
              ) : (
                items.map((user) => (
                  <tr
                    key={user.id}
                    className="border-b border-line/70 last:border-0 hover:bg-cream/60 transition-colors"
                  >
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-3">
                        <Avatar name={user.displayName} src={user.avatarUrl} size={34} />
                        <div className="min-w-0">
                          <p className="truncate text-[13.5px] font-semibold text-ink">
                            {user.displayName}
                          </p>
                          <p className="truncate text-xs text-ink-muted">{user.email}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-5 py-3">
                      <Badge tone={ROLE_BADGE_TONE[user.role]}>{ROLE_LABELS[user.role]}</Badge>
                    </td>
                    <td className="px-5 py-3">
                      {user.isActive ? (
                        <Badge tone="ok">
                          <CheckCircle2 size={12} /> Active
                        </Badge>
                      ) : (
                        <Badge tone="danger">
                          <Ban size={12} /> Suspended
                        </Badge>
                      )}
                    </td>
                    <td className="px-5 py-3 text-[13px] text-ink-muted">
                      {new Date(user.createdAt).toLocaleDateString('en-GB', {
                        day: '2-digit',
                        month: 'short',
                        year: 'numeric',
                      })}
                    </td>
                    <td className="px-5 py-3">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          onClick={() => setSelectedId(user.id)}
                          className="rounded-lg p-2 text-ink-soft hover:bg-line/70 hover:text-ink transition-colors"
                          title="View details"
                        >
                          <Eye size={16} />
                        </button>
                        {canManage && (
                          <button
                            onClick={() => openEdit(user)}
                            className="rounded-lg p-2 text-ink-soft hover:bg-line/70 hover:text-ink transition-colors"
                            title="Edit account"
                          >
                            <Pencil size={16} />
                          </button>
                        )}
                        {canBan && user.id !== currentUserId && (
                          <button
                            onClick={() => void toggleSuspend(user)}
                            disabled={suspendingId === user.id}
                            className={`rounded-lg p-2 transition-colors disabled:opacity-50 ${
                              user.isActive
                                ? 'text-danger hover:bg-danger-bg'
                                : 'text-forest-700 hover:bg-lime-100'
                            }`}
                            title={user.isActive ? 'Suspend account' : 'Reactivate account'}
                            aria-label={
                              user.isActive
                                ? `Suspend ${user.displayName}'s account`
                                : `Reactivate ${user.displayName}'s account`
                            }
                          >
                            {user.isActive ? <Ban size={16} /> : <CheckCircle2 size={16} />}
                          </button>
                        )}
                        {canDelete && user.id !== currentUserId && (
                          <button
                            onClick={() => void deleteAccount(user)}
                            disabled={deletingId === user.id}
                            className="rounded-lg p-2 text-danger hover:bg-danger-bg transition-colors disabled:opacity-50"
                            title="Delete account permanently"
                            aria-label={`Delete ${user.displayName}'s account`}
                          >
                            <Trash2 size={16} />
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <Pagination
          offset={offset}
          limit={PAGE_SIZE}
          total={total}
          count={items.length}
          onChange={setOffset}
        />
      </Card>

      {/* Detail panel */}
      {selected && (
        <UserDetailPanel
          user={selected}
          canBan={canBan}
          canManage={canManage}
          isSelf={selected.id === currentUserId}
          onClose={() => setSelectedId(null)}
          onEdit={() => openEdit(selected)}
          onChanged={(u) => setItems((prev) => prev.map((x) => (x.id === u.id ? u : x)))}
        />
      )}

      {/* Add / Edit modal */}
      <UserFormModal
        open={formOpen}
        user={editing}
        canAssignRole={can('roles.manage')}
        onClose={() => setFormOpen(false)}
        onSaved={onSaved}
      />

    </div>
  );
}
