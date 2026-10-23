-- Wildnote auth service - OTP codes table (schema auth).
-- Run AFTER 01-04 (see infrastructure/postgres/README_WINDOWS.md).
BEGIN;
CREATE TABLE IF NOT EXISTS auth.otp_codes (
    email VARCHAR(255) NOT NULL,
    purpose VARCHAR(20) NOT NULL CHECK (purpose IN ('signup', 'reset')),
    code_hash TEXT NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    last_sent_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL,
    consumed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (email, purpose)
);
-- Refresh-token rotation: marks the token that superseded this one so a
-- replay of a rotated token can be told apart from a logout/reset revoke.
ALTER TABLE auth.refresh_tokens
    ADD COLUMN IF NOT EXISTS replaced_by UUID;
COMMIT;
