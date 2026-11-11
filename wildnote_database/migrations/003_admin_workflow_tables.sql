-- Restore workflow tables from wildnote_database.sql on older local databases.
-- Run after 000, 001 and 002 as the database owner; existing rows are preserved.
BEGIN;
SET LOCAL lock_timeout = '10s';

CREATE TABLE IF NOT EXISTS biodiversity.species_proposals (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    proposed_by varchar(36) NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    suggested_species_key varchar(120),
    common_name varchar(255) NOT NULL,
    scientific_name varchar(255),
    description text,
    habitat_description text,
    distribution_description text,
    status varchar(20) NOT NULL DEFAULT 'pending',
    reviewed_by varchar(36) REFERENCES auth.users(id) ON DELETE SET NULL,
    review_notes text,
    reviewed_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT species_proposals_status_check CHECK (status IN ('pending', 'approved', 'rejected'))
);
CREATE INDEX IF NOT EXISTS idx_species_proposals_status_created
    ON biodiversity.species_proposals (status, created_at DESC);

CREATE TABLE IF NOT EXISTS community.content_reports (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    reporter_user_id varchar(36) NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    subject_type varchar(20) NOT NULL,
    subject_id uuid NOT NULL,
    reason_code varchar(60) NOT NULL,
    details text,
    status varchar(20) NOT NULL DEFAULT 'open',
    assigned_to varchar(36) REFERENCES auth.users(id) ON DELETE SET NULL,
    resolution text,
    resolved_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT content_reports_status_check CHECK (status IN ('open', 'in_review', 'resolved', 'dismissed')),
    CONSTRAINT content_reports_subject_type_check CHECK (subject_type IN ('post', 'comment'))
);
CREATE INDEX IF NOT EXISTS idx_content_reports_status_created
    ON community.content_reports (status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_content_reports_subject
    ON community.content_reports (subject_type, subject_id);

CREATE TABLE IF NOT EXISTS community.support_tickets (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id varchar(36) NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    subject varchar(255) NOT NULL,
    message text NOT NULL,
    category varchar(50) NOT NULL DEFAULT 'other',
    status varchar(20) NOT NULL DEFAULT 'open',
    assigned_to varchar(36) REFERENCES auth.users(id) ON DELETE SET NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT support_tickets_status_check CHECK (status IN ('open', 'in_progress', 'resolved', 'closed'))
);
CREATE INDEX IF NOT EXISTS idx_support_tickets_status_created_at
    ON community.support_tickets (status, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_support_tickets_user_id ON community.support_tickets (user_id);

CREATE TABLE IF NOT EXISTS community.support_ticket_messages (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    ticket_id uuid NOT NULL REFERENCES community.support_tickets(id) ON DELETE CASCADE,
    author_user_id varchar(36) REFERENCES auth.users(id) ON DELETE SET NULL,
    is_staff boolean NOT NULL DEFAULT false,
    body text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_support_ticket_messages_ticket
    ON community.support_ticket_messages (ticket_id, created_at);

ALTER TABLE community.posts
    ADD COLUMN IF NOT EXISTS moderation_reason text,
    ADD COLUMN IF NOT EXISTS moderated_by varchar(36) REFERENCES auth.users(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS moderated_at timestamptz;

ALTER TABLE community.comments
    ADD COLUMN IF NOT EXISTS moderation_reason text,
    ADD COLUMN IF NOT EXISTS moderated_by varchar(36) REFERENCES auth.users(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS moderated_at timestamptz;

GRANT SELECT, INSERT, UPDATE, DELETE ON
    biodiversity.species_proposals, community.content_reports,
    community.support_tickets, community.support_ticket_messages TO wildnote_dev;
COMMIT;
