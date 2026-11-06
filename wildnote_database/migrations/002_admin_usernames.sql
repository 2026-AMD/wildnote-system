-- Run after 000 and 001 as the database owner. No passwords or roles are changed.
BEGIN;
SET LOCAL lock_timeout = '10s';
ALTER TABLE auth.users ADD COLUMN IF NOT EXISTS username varchar(50);

-- Assign deterministic usernames to existing admins, preserving existing assignments.
DO $$
DECLARE
    account record;
    candidate text;
BEGIN
    FOR account IN
        SELECT u.id, u.email, bool_or(r.code = 'super_admin') AS is_super
        FROM auth.users u
        JOIN auth.user_roles ur ON ur.user_id = u.id
        JOIN auth.roles r ON r.id = ur.role_id
        WHERE u.username IS NULL
          AND r.code IN ('super_admin', 'science_moderator', 'community_manager')
        GROUP BY u.id, u.email ORDER BY u.id
    LOOP
        candidate := CASE WHEN account.is_super THEN 'admin'
            ELSE left(regexp_replace(lower(split_part(account.email, '@', 1)), '[^a-z0-9._-]', '', 'g'), 50) END;
        IF candidate !~ '^[a-z0-9][a-z0-9._-]{2,49}$'
           OR EXISTS (SELECT 1 FROM auth.users WHERE lower(username) = candidate) THEN
            candidate := 'admin_' || replace(account.id, '-', '');
        END IF;
        UPDATE auth.users SET username = candidate WHERE id = account.id;
    END LOOP;
END;
$$;
CREATE UNIQUE INDEX IF NOT EXISTS uq_auth_users_username_lower ON auth.users(lower(username));

CREATE TABLE IF NOT EXISTS auth.admin_audit_log (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_user_id varchar(36) REFERENCES auth.users(id) ON DELETE SET NULL,
    target_user_id varchar(36) REFERENCES auth.users(id) ON DELETE SET NULL,
    action_code varchar(80) NOT NULL,
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);
GRANT SELECT, INSERT, UPDATE, DELETE ON auth.admin_audit_log TO wildnote_dev;
COMMIT;
