import { useEffect, useState } from 'react';

import { driver } from '../../api/drivers';
import { Button } from '../ui/Button';
import { Input } from '../ui/Input';
import { Modal } from '../ui/Modal';
import { Select } from '../ui/Input';
import type { AdminUser, RoleCode } from '../../types';

const ADMIN_ROLE_OPTIONS = [
  { value: 'SCIENCE_MOD', label: 'Science Moderator' },
  { value: 'COMMUNITY_MGR', label: 'Community Manager' },
] as const;

const ASSIGNABLE_ROLE_OPTIONS: { value: Exclude<RoleCode, 'SUPER_ADMIN'>; label: string }[] = [
  { value: 'CITIZEN', label: 'Citizen' },
  ...ADMIN_ROLE_OPTIONS,
];

interface UserFormModalProps {
  open: boolean;
  user: AdminUser | null; // null = add mode
  canAssignRole: boolean;
  onClose: () => void;
  onSaved: (user: AdminUser) => void;
}

export function UserFormModal({ open, user, canAssignRole, onClose, onSaved }: UserFormModalProps) {
  const isEdit = user !== null;

  const [displayName, setDisplayName] = useState('');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState<RoleCode>('SCIENCE_MOD');
  const [password, setPassword] = useState('');
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open) {
      setDisplayName(user?.displayName ?? '');
      setUsername(user?.username ?? '');
      setEmail(user?.email ?? '');
      setRole(user?.role ?? 'SCIENCE_MOD');
      setPassword('');
      setError(null);
    }
  }, [open, user]);

  async function onSubmit() {
    setSaving(true);
    setError(null);
    try {
      if (isEdit) {
        let updated = await driver.updateUser(user.id, { displayName });
        if (canAssignRole && role !== user.role && role !== 'SUPER_ADMIN') {
          updated = await driver.setUserRole(user.id, role);
        }
        onSaved(updated);
      } else {
        if (role === 'CITIZEN' || role === 'SUPER_ADMIN') {
          throw new Error('Choose a moderator or community manager role for a new admin account.');
        }
        const created = await driver.createUser({ username, displayName, email, password, role });
        onSaved(created);
      }
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong.');
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal
      open={open}
      title={isEdit ? 'Edit Account' : 'Add New Account'}
      onClose={onClose}
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>
            Cancel
          </Button>
          <Button
            loading={saving}
            onClick={() => void onSubmit()}
            disabled={!displayName.trim() || (!isEdit && (!/^[a-z0-9][a-z0-9._-]{2,49}$/i.test(username.trim()) || !email || password.length < 8))}
          >
            {isEdit ? 'Save Changes' : 'Add Account'}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        {(!isEdit || user.username) && (
          <Input
            label="Username"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            disabled={isEdit}
            autoComplete="off"
            placeholder="science.admin"
            hint="Use this username to sign in. 3–50 letters, numbers, dots, underscores or hyphens."
          />
        )}
        <Input
          label="Display name"
          placeholder="e.g. Alex Nguyen"
          value={displayName}
          onChange={(e) => setDisplayName(e.target.value)}
        />
        <Input
          label="Recovery email"
          type="email"
          placeholder="user@wildnote.vn"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          disabled={isEdit}
          hint={isEdit ? 'Email cannot be changed here.' : 'Use the administrator’s real Gmail/email for password recovery. No OTP is required to log in.'}
        />
        {!isEdit && (
          <Input
            label="Temporary password"
            type="password"
            autoComplete="new-password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            hint="At least 8 characters, including a letter and a number. Give this password and the username to the administrator."
          />
        )}
        <Select
          label="Account role"
          value={role}
          onChange={(e) => setRole(e.target.value as RoleCode)}
          disabled={!canAssignRole}
          hint={isEdit
            ? canAssignRole
              ? 'Role assignments are saved to the authentication database.'
              : 'Only the Super Admin can change account roles.'
            : 'Creates a moderator or community manager account.'}
        >
          {(isEdit
            ? role === 'SUPER_ADMIN'
              ? [{ value: 'SUPER_ADMIN' as const, label: 'Super Admin (current)' }, ...ASSIGNABLE_ROLE_OPTIONS]
              : ASSIGNABLE_ROLE_OPTIONS
            : ADMIN_ROLE_OPTIONS
          ).map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </Select>
        {!isEdit && (
          <p className="-mt-2 text-[12px] text-ink-muted">
            Feature access is configured in Roles &amp; Permissions and applies to every account with this role.
          </p>
        )}

        {error && (
          <p className="rounded-xl bg-danger-bg px-3.5 py-2.5 text-[13px] text-danger">{error}</p>
        )}
      </div>
    </Modal>
  );
}
