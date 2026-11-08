-- Run as the database owner after importing wildnote_database.sql.
-- Additive and safe to run again; no existing users or identities are changed.
BEGIN;
SET LOCAL lock_timeout = '10s';
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_schema='auth' AND table_name='users'
                 AND column_name='id' AND data_type='uuid') THEN
        RAISE EXCEPTION 'Run 000_auth_id_compatibility.sql before the SSO migration';
    END IF;
END;
$$;
CREATE TABLE IF NOT EXISTS auth.oauth_accounts (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id varchar(36) NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    provider varchar(30) NOT NULL,
    provider_subject varchar(255) NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_auth_oauth_provider_subject
    ON auth.oauth_accounts (provider, provider_subject);
CREATE INDEX IF NOT EXISTS idx_oauth_accounts_user_id ON auth.oauth_accounts (user_id);

CREATE TABLE IF NOT EXISTS auth.oauth_login_attempts (
    state_hash varchar(64) PRIMARY KEY,
    provider varchar(30) NOT NULL,
    redirect_uri text NOT NULL,
    client_state varchar(256) NOT NULL,
    code_challenge varchar(43) NOT NULL,
    browser_hash varchar(64) NOT NULL,
    nonce varchar(64) NOT NULL,
    provider_verifier varchar(128) NOT NULL,
    expires_at timestamptz NOT NULL,
    callback_used_at timestamptz,
    code_hash varchar(64) UNIQUE,
    exchanged_at timestamptz,
    user_id varchar(36) REFERENCES auth.users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS ix_oauth_login_attempts_expires_at ON auth.oauth_login_attempts (expires_at);
-- Match the service role used by the shared database baseline.
GRANT SELECT, INSERT, UPDATE, DELETE ON auth.oauth_accounts, auth.oauth_login_attempts TO wildnote_dev;
COMMIT;
