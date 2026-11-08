-- Persist customer profile fields and support immediate session invalidation
-- plus email-confirmed account deletion. Existing rows are preserved.
BEGIN;
SET LOCAL lock_timeout = '10s';

ALTER TABLE auth.users
    ADD COLUMN IF NOT EXISTS phone varchar(30),
    ADD COLUMN IF NOT EXISTS location varchar(255),
    ADD COLUMN IF NOT EXISTS session_version integer NOT NULL DEFAULT 0;

ALTER TABLE auth.otp_codes
    DROP CONSTRAINT IF EXISTS otp_codes_purpose_check;
ALTER TABLE auth.otp_codes
    ADD CONSTRAINT otp_codes_purpose_check
    CHECK (purpose IN ('signup', 'reset', 'delete'));

CREATE TABLE IF NOT EXISTS auth.account_deletion_tokens (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id varchar(36) NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    token_hash text UNIQUE NOT NULL,
    expires_at timestamptz NOT NULL,
    used_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_account_deletion_tokens_user_id
    ON auth.account_deletion_tokens (user_id);

GRANT SELECT, INSERT, UPDATE, DELETE ON auth.account_deletion_tokens TO wildnote_dev;
COMMIT;
