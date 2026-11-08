-- Upgrade the older UUID auth schema to the String(36) contract used by service_auth.
-- Run as the database owner before 001_oauth_login.sql. IDs and records are preserved.
BEGIN;
SET LOCAL lock_timeout = '10s';
SET LOCAL statement_timeout = '60s';

DO $migration$
DECLARE
    item record;
    default_expression text;
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM information_schema.columns
        WHERE table_schema = 'auth' AND table_name IN ('users', 'roles')
          AND column_name = 'id' AND data_type = 'uuid'
    ) THEN
        RETURN;
    END IF;

    -- Preserve UUID identities for consumers outside Auth (as in the newer baseline).
    ALTER TABLE auth.users ADD COLUMN IF NOT EXISTS user_uuid uuid;
    UPDATE auth.users SET user_uuid = id::uuid WHERE user_uuid IS NULL;
    ALTER TABLE auth.users ALTER COLUMN user_uuid SET NOT NULL;
    CREATE UNIQUE INDEX IF NOT EXISTS uq_auth_users_user_uuid ON auth.users(user_uuid);

    -- Repoint the legacy leaderboard to the stable UUID before changing users.id.
    -- CREATE OR REPLACE retains the view's owner, grants and output contract.
    IF to_regclass('community.v_leaderboard_top') IS NOT NULL THEN
        CREATE OR REPLACE VIEW community.v_leaderboard_top AS
        SELECT t.user_id,
               COALESCE(u.display_name, 'Unknown'::varchar) AS display_name,
               sum(t.points)::integer AS total_xp,
               dense_rank() OVER (ORDER BY sum(t.points) DESC, t.user_id) AS rank
        FROM community.xp_transactions t
        LEFT JOIN auth.users u ON u.user_uuid = t.user_id
        GROUP BY t.user_id, u.display_name;
    END IF;

    -- Record and restore the original foreign-key actions in this transaction.
    CREATE TEMP TABLE auth_id_fk_restore ON COMMIT DROP AS
    SELECT n.nspname AS schema_name, c.relname AS table_name, k.conname,
           pg_get_constraintdef(k.oid) AS definition,
           k.conkey, k.conrelid
    FROM pg_constraint k
    JOIN pg_class c ON c.oid = k.conrelid
    JOIN pg_namespace n ON n.oid = c.relnamespace
    WHERE k.contype = 'f'
      AND k.confrelid IN ('auth.users'::regclass, 'auth.roles'::regclass)
      AND k.confkey = ARRAY[1]::smallint[];

    IF EXISTS (SELECT 1 FROM auth_id_fk_restore WHERE schema_name <> 'auth' OR cardinality(conkey) <> 1) THEN
        RAISE EXCEPTION 'Unexpected external/composite auth ID foreign key; review before migrating';
    END IF;

    CREATE TEMP TABLE auth_id_columns ON COMMIT DROP AS
    SELECT 'users'::name AS table_name, 'id'::name AS column_name
    UNION SELECT 'roles'::name, 'id'::name
    UNION
    SELECT f.table_name, a.attname
    FROM auth_id_fk_restore f
    JOIN pg_attribute a ON a.attrelid = f.conrelid AND a.attnum = f.conkey[1];

    FOR item IN SELECT * FROM auth_id_fk_restore LOOP
        EXECUTE format('ALTER TABLE %I.%I DROP CONSTRAINT %I', item.schema_name, item.table_name, item.conname);
    END LOOP;

    FOR item IN
        SELECT c.table_name, c.column_name, c.column_default
        FROM information_schema.columns c JOIN auth_id_columns a
          ON a.table_name = c.table_name AND a.column_name = c.column_name
        WHERE c.table_schema = 'auth' AND c.data_type = 'uuid'
    LOOP
        default_expression := item.column_default;
        EXECUTE format('ALTER TABLE auth.%I ALTER COLUMN %I DROP DEFAULT', item.table_name, item.column_name);
        EXECUTE format('ALTER TABLE auth.%I ALTER COLUMN %I TYPE varchar(36) USING %I::text',
                       item.table_name, item.column_name, item.column_name);
        IF default_expression IS NOT NULL THEN
            EXECUTE format('ALTER TABLE auth.%I ALTER COLUMN %I SET DEFAULT (%s)::varchar(36)',
                           item.table_name, item.column_name, default_expression);
        END IF;
    END LOOP;

    FOR item IN SELECT * FROM auth_id_fk_restore LOOP
        EXECUTE format('ALTER TABLE %I.%I ADD CONSTRAINT %I %s',
                       item.schema_name, item.table_name, item.conname, item.definition);
    END LOOP;
END;
$migration$;

-- Keep both representations consistent for future registrations.
CREATE OR REPLACE FUNCTION auth.fn_sync_user_uuid() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    NEW.user_uuid := NEW.id::uuid;
    RETURN NEW;
END;
$$;
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_schema='auth' AND table_name='users' AND column_name='user_uuid')
       AND NOT EXISTS (SELECT 1 FROM pg_trigger
                       WHERE tgrelid='auth.users'::regclass AND tgname='trg_auth_users_sync_uuid') THEN
        CREATE TRIGGER trg_auth_users_sync_uuid BEFORE INSERT OR UPDATE OF id ON auth.users
        FOR EACH ROW EXECUTE FUNCTION auth.fn_sync_user_uuid();
    END IF;
END;
$$;
COMMIT;
