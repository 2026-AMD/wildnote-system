-- Wildnote database baseline - DRAFT v1.2 - RBAC + score-only Top-3; group approval required; validate requirements and approve before migration.
-- PostgreSQL 15+; No direct SQL FKs across microservice schemas.
BEGIN;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS biodiversity;
CREATE SCHEMA IF NOT EXISTS ai_vision;
CREATE SCHEMA IF NOT EXISTS community;
CREATE SCHEMA IF NOT EXISTS chatbot;
CREATE TABLE IF NOT EXISTS auth.users (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash TEXT,
    display_name VARCHAR(150) NOT NULL,
    avatar_url TEXT,
    is_active BOOLEAN NOT NULL DEFAULT true,
    is_verified BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS auth.roles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(50) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    is_system BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS auth.permissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    code VARCHAR(120) NOT NULL UNIQUE,
    service_name VARCHAR(40) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS auth.user_roles (
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    role_id UUID NOT NULL REFERENCES auth.roles(id) ON DELETE RESTRICT,
    assigned_by UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (user_id, role_id)
);
CREATE TABLE IF NOT EXISTS auth.role_permissions (
    role_id UUID NOT NULL REFERENCES auth.roles(id) ON DELETE CASCADE,
    permission_id UUID NOT NULL REFERENCES auth.permissions(id) ON DELETE CASCADE,
    PRIMARY KEY (role_id, permission_id)
);
CREATE INDEX IF NOT EXISTS idx_auth_user_roles_role_id ON auth.user_roles(role_id);
CREATE INDEX IF NOT EXISTS idx_auth_user_roles_assigned_by ON auth.user_roles(assigned_by);
CREATE INDEX IF NOT EXISTS idx_auth_role_permissions_permission_id ON auth.role_permissions(permission_id);
CREATE TABLE IF NOT EXISTS auth.oauth_accounts (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    user_id UUID NOT NULL,
    provider VARCHAR(30) NOT NULL,
    provider_subject VARCHAR(255) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (user_id) REFERENCES auth.users(id)
);
CREATE TABLE IF NOT EXISTS auth.refresh_tokens (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    user_id UUID NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (user_id) REFERENCES auth.users(id)
);
CREATE TABLE IF NOT EXISTS auth.password_reset_tokens (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    user_id UUID NOT NULL,
    token_hash TEXT NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    used_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (user_id) REFERENCES auth.users(id)
);
CREATE TABLE IF NOT EXISTS biodiversity.species (
    species_key VARCHAR(120) PRIMARY KEY NOT NULL,
    common_name VARCHAR(255) NOT NULL,
    scientific_name VARCHAR(255),
    local_name VARCHAR(255),
    color_description TEXT,
    habitat_description TEXT,
    distribution_description TEXT,
    warning_text TEXT,
    description TEXT,
    conservation_status VARCHAR(30),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS biodiversity.species_media (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    species_key VARCHAR(120) NOT NULL,
    object_key TEXT NOT NULL,
    alt_text TEXT,
    photographer VARCHAR(255),
    license_name VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (species_key) REFERENCES biodiversity.species(species_key)
);
CREATE TABLE IF NOT EXISTS biodiversity.observations (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    user_id UUID NOT NULL,
    species_key VARCHAR(120) NOT NULL,
    scan_id UUID,
    latitude NUMERIC(9,6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude NUMERIC(9,6) NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    observed_at TIMESTAMPTZ NOT NULL,
    notes TEXT,
    visibility VARCHAR(20) NOT NULL DEFAULT 'public',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (species_key) REFERENCES biodiversity.species(species_key)
);
CREATE TABLE IF NOT EXISTS biodiversity.observation_media (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    observation_id UUID NOT NULL,
    object_key TEXT NOT NULL,
    caption TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (observation_id) REFERENCES biodiversity.observations(id)
);
CREATE TABLE IF NOT EXISTS biodiversity.moderation_actions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    observation_id UUID NOT NULL,
    moderator_user_id UUID NOT NULL,
    action VARCHAR(20) NOT NULL,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (observation_id) REFERENCES biodiversity.observations(id)
);
CREATE TABLE IF NOT EXISTS ai_vision.scans (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    user_id UUID,
    image_object_key TEXT NOT NULL,
    status VARCHAR(25) NOT NULL DEFAULT 'active',
    model_version VARCHAR(80),
    selected_species_key VARCHAR(120),
    match_score DOUBLE PRECISION CHECK (match_score BETWEEN -1 AND 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ
);
CREATE TABLE IF NOT EXISTS ai_vision.scan_predictions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    scan_id UUID NOT NULL,
    species_key VARCHAR(120),
    similarity_score DOUBLE PRECISION NOT NULL CHECK (similarity_score BETWEEN -1 AND 1),
    model_version VARCHAR(80),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (scan_id) REFERENCES ai_vision.scans(id)
);
CREATE TABLE IF NOT EXISTS ai_vision.scan_feedback (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    scan_id UUID NOT NULL,
    user_id UUID,
    feedback_type VARCHAR(25) NOT NULL,
    correct_species_key VARCHAR(120),
    comment TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (scan_id) REFERENCES ai_vision.scans(id)
);
CREATE TABLE IF NOT EXISTS community.posts (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    author_user_id UUID,
    body TEXT NOT NULL,
    visibility VARCHAR(20) NOT NULL DEFAULT 'public',
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS community.post_media (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    post_id UUID NOT NULL,
    object_key TEXT NOT NULL,
    media_type VARCHAR(20) NOT NULL,
    sort_order SMALLINT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (post_id) REFERENCES community.posts(id)
);
CREATE TABLE IF NOT EXISTS community.comments (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    post_id UUID NOT NULL,
    author_user_id UUID,
    parent_comment_id UUID,
    body TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (post_id) REFERENCES community.posts(id),
    FOREIGN KEY (parent_comment_id) REFERENCES community.comments(id)
);
CREATE TABLE IF NOT EXISTS community.post_reactions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    post_id UUID NOT NULL,
    user_id UUID,
    reaction_type VARCHAR(20) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (post_id) REFERENCES community.posts(id)
);
CREATE TABLE IF NOT EXISTS community.field_journals (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    owner_user_id UUID,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS community.journal_entries (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    journal_id UUID NOT NULL,
    observation_id UUID,
    scan_id UUID,
    species_key VARCHAR(120),
    entry_text TEXT,
    observed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (journal_id) REFERENCES community.field_journals(id)
);
CREATE TABLE IF NOT EXISTS community.events (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    created_by_user_id UUID,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ,
    location_label VARCHAR(255),
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS community.event_participants (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    event_id UUID NOT NULL,
    user_id UUID,
    participation_status VARCHAR(20) NOT NULL,
    joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (event_id) REFERENCES community.events(id)
);
CREATE TABLE IF NOT EXISTS community.badges (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    code VARCHAR(80) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    description TEXT,
    icon_object_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS community.user_badges (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    badge_id UUID NOT NULL,
    user_id UUID,
    awarded_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (badge_id) REFERENCES community.badges(id)
);
CREATE TABLE IF NOT EXISTS community.xp_transactions (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    user_id UUID,
    points INTEGER NOT NULL CHECK (points <> 0),
    reason_code VARCHAR(80) NOT NULL,
    source_type VARCHAR(40),
    source_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS community.conservation_challenges (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,
    reward_xp INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS community.challenge_participants (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    challenge_id UUID NOT NULL,
    user_id UUID,
    status VARCHAR(20) NOT NULL DEFAULT 'active',
    joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ,
    FOREIGN KEY (challenge_id) REFERENCES community.conservation_challenges(id)
);
CREATE TABLE IF NOT EXISTS chatbot.conversations (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    user_id UUID,
    title VARCHAR(200),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS chatbot.messages (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    conversation_id UUID NOT NULL,
    content TEXT NOT NULL,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user','assistant','system','tool')),
    model_name VARCHAR(80),
    tokens_used INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (conversation_id) REFERENCES chatbot.conversations(id)
);
CREATE TABLE IF NOT EXISTS chatbot.message_feedback (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    message_id UUID NOT NULL,
    user_id UUID,
    rating SMALLINT NOT NULL CHECK (rating IN (-1, 1)),
    comment TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (message_id) REFERENCES chatbot.messages(id)
);
CREATE INDEX IF NOT EXISTS idx_oauth_accounts_user_id ON auth.oauth_accounts (user_id);
CREATE INDEX IF NOT EXISTS idx_refresh_tokens_user_id ON auth.refresh_tokens (user_id);
CREATE INDEX IF NOT EXISTS idx_password_reset_tokens_user_id ON auth.password_reset_tokens (user_id);
CREATE INDEX IF NOT EXISTS idx_species_media_species_key ON biodiversity.species_media (species_key);
CREATE INDEX IF NOT EXISTS idx_observations_user_id ON biodiversity.observations (user_id);
CREATE INDEX IF NOT EXISTS idx_observations_species_key ON biodiversity.observations (species_key);
CREATE INDEX IF NOT EXISTS idx_observations_scan_id ON biodiversity.observations (scan_id);
CREATE INDEX IF NOT EXISTS idx_observation_media_observation_id ON biodiversity.observation_media (observation_id);
CREATE INDEX IF NOT EXISTS idx_moderation_actions_observation_id ON biodiversity.moderation_actions (observation_id);
CREATE INDEX IF NOT EXISTS idx_moderation_actions_moderator_user_id ON biodiversity.moderation_actions (moderator_user_id);
CREATE INDEX IF NOT EXISTS idx_scans_user_id ON ai_vision.scans (user_id);
CREATE INDEX IF NOT EXISTS idx_scans_selected_species_key ON ai_vision.scans (selected_species_key);
CREATE INDEX IF NOT EXISTS idx_scan_predictions_scan_id ON ai_vision.scan_predictions (scan_id);
CREATE INDEX IF NOT EXISTS idx_scan_predictions_species_key ON ai_vision.scan_predictions (species_key);
CREATE INDEX IF NOT EXISTS idx_scan_feedback_scan_id ON ai_vision.scan_feedback (scan_id);
CREATE INDEX IF NOT EXISTS idx_scan_feedback_user_id ON ai_vision.scan_feedback (user_id);
CREATE INDEX IF NOT EXISTS idx_scan_feedback_correct_species_key ON ai_vision.scan_feedback (correct_species_key);
CREATE INDEX IF NOT EXISTS idx_posts_author_user_id ON community.posts (author_user_id);
CREATE INDEX IF NOT EXISTS idx_post_media_post_id ON community.post_media (post_id);
CREATE INDEX IF NOT EXISTS idx_comments_post_id ON community.comments (post_id);
CREATE INDEX IF NOT EXISTS idx_comments_author_user_id ON community.comments (author_user_id);
CREATE INDEX IF NOT EXISTS idx_comments_parent_comment_id ON community.comments (parent_comment_id);
CREATE INDEX IF NOT EXISTS idx_post_reactions_post_id ON community.post_reactions (post_id);
CREATE INDEX IF NOT EXISTS idx_post_reactions_user_id ON community.post_reactions (user_id);
CREATE INDEX IF NOT EXISTS idx_field_journals_owner_user_id ON community.field_journals (owner_user_id);
CREATE INDEX IF NOT EXISTS idx_journal_entries_journal_id ON community.journal_entries (journal_id);
CREATE INDEX IF NOT EXISTS idx_journal_entries_observation_id ON community.journal_entries (observation_id);
CREATE INDEX IF NOT EXISTS idx_journal_entries_scan_id ON community.journal_entries (scan_id);
CREATE INDEX IF NOT EXISTS idx_journal_entries_species_key ON community.journal_entries (species_key);
CREATE INDEX IF NOT EXISTS idx_events_created_by_user_id ON community.events (created_by_user_id);
CREATE INDEX IF NOT EXISTS idx_event_participants_event_id ON community.event_participants (event_id);
CREATE INDEX IF NOT EXISTS idx_event_participants_user_id ON community.event_participants (user_id);
CREATE INDEX IF NOT EXISTS idx_user_badges_badge_id ON community.user_badges (badge_id);
CREATE INDEX IF NOT EXISTS idx_user_badges_user_id ON community.user_badges (user_id);
CREATE INDEX IF NOT EXISTS idx_xp_transactions_user_id ON community.xp_transactions (user_id);
CREATE INDEX IF NOT EXISTS idx_challenge_participants_challenge_id ON community.challenge_participants (challenge_id);
CREATE INDEX IF NOT EXISTS idx_challenge_participants_user_id ON community.challenge_participants (user_id);
CREATE INDEX IF NOT EXISTS idx_conversations_user_id ON chatbot.conversations (user_id);
CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON chatbot.messages (conversation_id);
CREATE INDEX IF NOT EXISTS idx_message_feedback_message_id ON chatbot.message_feedback (message_id);
CREATE INDEX IF NOT EXISTS idx_message_feedback_user_id ON chatbot.message_feedback (user_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_auth_oauth_provider_subject ON auth.oauth_accounts (provider, provider_subject);
CREATE INDEX IF NOT EXISTS idx_ai_prediction_score_order ON ai_vision.scan_predictions (scan_id, similarity_score DESC, id ASC);
CREATE UNIQUE INDEX IF NOT EXISTS uq_community_user_badge ON community.user_badges (user_id, badge_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_community_event_user ON community.event_participants (event_id, user_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_community_challenge_user ON community.challenge_participants (challenge_id, user_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_community_post_user_reaction ON community.post_reactions (post_id, user_id, reaction_type);
COMMIT;
