import { Check } from 'lucide-react';
import { useState } from 'react';

import { Button } from '../ui/Button';
import { Modal } from '../ui/Modal';
import type { RoleSummary } from '../../types';
import { permissionLabel } from '../../rbac/permissionLabels';

// Super Admin-only editor for the persisted permission codes assigned to a role.
interface RolePermissionsModalProps {
  role: RoleSummary;
  /** Union of every permission tag in use — the catalogue to pick from. */
  catalogue: string[];
  onClose: () => void;
  /** Receives the full, ordered permission list for the role. */
  onSave: (permissions: string[]) => Promise<void>;
}

const sameSet = (a: string[], b: string[]) => {
  if (a.length !== b.length) return false;
  const sortedA = [...a].sort();
  const sortedB = [...b].sort();
  return sortedA.every((p, i) => p === sortedB[i]);
};

export function RolePermissionsModal({
  role,
  catalogue,
  onClose,
  onSave,
}: RolePermissionsModalProps) {
  const [selected, setSelected] = useState<string[]>(role.permissions);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Role's own permissions first, then everything else available.
  const ordered = [
    ...catalogue.filter((p) => selected.includes(p)),
    ...catalogue.filter((p) => !selected.includes(p)),
  ];

  const dirty = !sameSet(selected, role.permissions);

  function toggle(permission: string) {
    setSelected((prev) =>
      prev.includes(permission)
        ? prev.filter((p) => p !== permission)
        : [...prev, permission],
    );
  }

  async function save() {
    setSaving(true);
    setError(null);
    try {
      // Save in catalogue order so the card chips stay tidy.
      await onSave(ordered.filter((p) => selected.includes(p)));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal
      open
      width="max-w-xl"
      title={`Permissions — ${role.name}`}
      onClose={onClose}
      footer={
        <>
          <Button variant="ghost" onClick={onClose} disabled={saving}>
            Cancel
          </Button>
          <Button loading={saving} disabled={!dirty} onClick={() => void save()}>
            Save changes
          </Button>
        </>
      }
    >
      <p className="text-[13px] text-ink-muted">
        {role.description} ·{' '}
        <span className="font-semibold text-ink-soft">
          {selected.length} of {catalogue.length}
        </span>{' '}
        permissions enabled
      </p>

      {/* Permission toggles */}
      <div className="mt-3.5 max-h-72 space-y-1.5 overflow-y-auto pr-1">
        {catalogue.length === 0 ? (
          <p className="rounded-xl bg-cream border border-line px-3.5 py-3 text-[13px] text-ink-muted">
            No permission features are available in the backend catalogue.
          </p>
        ) : (
          ordered.map((permission) => {
            const on = selected.includes(permission);
            return (
              <button
                key={permission}
                type="button"
                onClick={() => toggle(permission)}
                className={`flex w-full items-center gap-3 rounded-xl border px-3.5 py-2.5 text-left transition-colors ${
                  on
                    ? 'border-forest-900/30 bg-lime-100/60'
                    : 'border-line bg-panel hover:bg-cream'
                }`}
              >
                <span
                  className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-md border transition-colors ${
                    on
                      ? 'border-forest-900 bg-forest-900 text-white'
                      : 'border-line-strong bg-panel'
                  }`}
                >
                  {on && <Check size={13} strokeWidth={3} />}
                </span>
                <span className={`text-[13.5px] ${on ? 'font-semibold text-ink' : 'text-ink-soft'}`}>
                  {permissionLabel(permission)}
                </span>
                <span className="ml-auto text-[11px] text-ink-muted">{permission}</span>
                {on && (
                  <span className="text-[11px] font-semibold text-forest-700">granted</span>
                )}
              </button>
            );
          })
        )}
      </div>

      {error && (
        <p className="mt-3 rounded-xl bg-danger-bg px-3.5 py-2.5 text-[13px] text-danger">
          {error}
        </p>
      )}
    </Modal>
  );
}
