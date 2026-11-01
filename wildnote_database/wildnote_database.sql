--
-- PostgreSQL database dump
--

\restrict GvJlMXX1FsNmkNng3AVWg5KSkH4ln9BWgIQDBF6juChVoiCjo1ToD649Zdet3Fr

-- Dumped from database version 18.4
-- Dumped by pg_dump version 18.4

-- Started on 2026-11-01 22:00:01

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- TOC entry 9 (class 2615 OID 25134)
-- Name: ai_vision; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA ai_vision;


ALTER SCHEMA ai_vision OWNER TO postgres;

--
-- TOC entry 7 (class 2615 OID 25132)
-- Name: auth; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA auth;


ALTER SCHEMA auth OWNER TO postgres;

--
-- TOC entry 8 (class 2615 OID 25133)
-- Name: biodiversity; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA biodiversity;


ALTER SCHEMA biodiversity OWNER TO postgres;

--
-- TOC entry 11 (class 2615 OID 25136)
-- Name: chatbot; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA chatbot;


ALTER SCHEMA chatbot OWNER TO postgres;

--
-- TOC entry 10 (class 2615 OID 25135)
-- Name: community; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA community;


ALTER SCHEMA community OWNER TO postgres;

--
-- TOC entry 2 (class 3079 OID 25094)
-- Name: pgcrypto; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA public;


--
-- TOC entry 5596 (class 0 OID 0)
-- Dependencies: 2
-- Name: EXTENSION pgcrypto; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION pgcrypto IS 'cryptographic functions';


--
-- TOC entry 304 (class 1255 OID 33316)
-- Name: fn_init_user_xp(); Type: FUNCTION; Schema: auth; Owner: postgres
--

CREATE FUNCTION auth.fn_init_user_xp() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    INSERT INTO community.user_xp (user_id, total_xp, level)
    VALUES (NEW.user_uuid, 0, 1)
    ON CONFLICT (user_id) DO NOTHING;
    RETURN NEW;
END;
$$;


ALTER FUNCTION auth.fn_init_user_xp() OWNER TO postgres;

--
-- TOC entry 303 (class 1255 OID 33314)
-- Name: fn_sync_user_uuid(); Type: FUNCTION; Schema: auth; Owner: postgres
--

CREATE FUNCTION auth.fn_sync_user_uuid() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.user_uuid := NEW.id::uuid;
    RETURN NEW;
END;
$$;


ALTER FUNCTION auth.fn_sync_user_uuid() OWNER TO postgres;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- TOC entry 240 (class 1259 OID 25422)
-- Name: scan_feedback; Type: TABLE; Schema: ai_vision; Owner: postgres
--

CREATE TABLE ai_vision.scan_feedback (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    scan_id uuid NOT NULL,
    user_id uuid,
    feedback_type character varying(25) NOT NULL,
    correct_species_key character varying(120),
    comment text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE ai_vision.scan_feedback OWNER TO postgres;

--
-- TOC entry 239 (class 1259 OID 25405)
-- Name: scan_predictions; Type: TABLE; Schema: ai_vision; Owner: postgres
--

CREATE TABLE ai_vision.scan_predictions (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    scan_id uuid NOT NULL,
    species_key character varying(120),
    similarity_score double precision NOT NULL,
    model_version character varying(80),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT scan_predictions_similarity_score_check CHECK (((similarity_score >= ('-1'::integer)::double precision) AND (similarity_score <= (1)::double precision)))
);


ALTER TABLE ai_vision.scan_predictions OWNER TO postgres;

--
-- TOC entry 238 (class 1259 OID 25390)
-- Name: scans; Type: TABLE; Schema: ai_vision; Owner: postgres
--

CREATE TABLE ai_vision.scans (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    image_object_key text NOT NULL,
    status character varying(25) DEFAULT 'active'::character varying NOT NULL,
    model_version character varying(80),
    selected_species_key character varying(120),
    match_score double precision,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    completed_at timestamp with time zone,
    CONSTRAINT scans_match_score_check CHECK (((match_score >= ('-1'::integer)::double precision) AND (match_score <= (1)::double precision)))
);


ALTER TABLE ai_vision.scans OWNER TO postgres;

--
-- TOC entry 260 (class 1259 OID 26050)
-- Name: admin_audit_log; Type: TABLE; Schema: auth; Owner: postgres
--

CREATE TABLE auth.admin_audit_log (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    actor_user_id character varying(36),
    target_user_id character varying(36),
    action_code character varying(80) NOT NULL,
    payload jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE auth.admin_audit_log OWNER TO postgres;

--
-- TOC entry 230 (class 1259 OID 25234)
-- Name: oauth_accounts; Type: TABLE; Schema: auth; Owner: wildnote_dev
--

CREATE TABLE auth.oauth_accounts (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id character varying(36) NOT NULL,
    provider character varying(30) NOT NULL,
    provider_subject character varying(255) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE auth.oauth_accounts OWNER TO wildnote_dev;

--
-- TOC entry 257 (class 1259 OID 25761)
-- Name: otp_codes; Type: TABLE; Schema: auth; Owner: wildnote_dev
--

CREATE TABLE auth.otp_codes (
    email character varying(255) NOT NULL,
    purpose character varying(20) NOT NULL,
    code_hash text NOT NULL,
    attempts integer DEFAULT 0 NOT NULL,
    last_sent_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    consumed_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT otp_codes_purpose_check CHECK (((purpose)::text = ANY ((ARRAY['signup'::character varying, 'reset'::character varying])::text[])))
);


ALTER TABLE auth.otp_codes OWNER TO wildnote_dev;

--
-- TOC entry 232 (class 1259 OID 25272)
-- Name: password_reset_tokens; Type: TABLE; Schema: auth; Owner: wildnote_dev
--

CREATE TABLE auth.password_reset_tokens (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id character varying(36) NOT NULL,
    token_hash text NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE auth.password_reset_tokens OWNER TO wildnote_dev;

--
-- TOC entry 227 (class 1259 OID 25175)
-- Name: permissions; Type: TABLE; Schema: auth; Owner: wildnote_dev
--

CREATE TABLE auth.permissions (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    code character varying(120) NOT NULL,
    service_name character varying(40) NOT NULL,
    description text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE auth.permissions OWNER TO wildnote_dev;

--
-- TOC entry 231 (class 1259 OID 25251)
-- Name: refresh_tokens; Type: TABLE; Schema: auth; Owner: wildnote_dev
--

CREATE TABLE auth.refresh_tokens (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id character varying(36) NOT NULL,
    token_hash text NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    revoked_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    replaced_by uuid
);


ALTER TABLE auth.refresh_tokens OWNER TO wildnote_dev;

--
-- TOC entry 229 (class 1259 OID 25214)
-- Name: role_permissions; Type: TABLE; Schema: auth; Owner: wildnote_dev
--

CREATE TABLE auth.role_permissions (
    role_id character varying(36) NOT NULL,
    permission_id uuid NOT NULL
);


ALTER TABLE auth.role_permissions OWNER TO wildnote_dev;

--
-- TOC entry 226 (class 1259 OID 25158)
-- Name: roles; Type: TABLE; Schema: auth; Owner: wildnote_dev
--

CREATE TABLE auth.roles (
    id character varying(36) DEFAULT (gen_random_uuid())::character varying NOT NULL,
    code character varying(50) NOT NULL,
    name character varying(100) NOT NULL,
    description text,
    is_system boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE auth.roles OWNER TO wildnote_dev;

--
-- TOC entry 228 (class 1259 OID 25190)
-- Name: user_roles; Type: TABLE; Schema: auth; Owner: wildnote_dev
--

CREATE TABLE auth.user_roles (
    user_id character varying(36) NOT NULL,
    role_id character varying(36) NOT NULL,
    assigned_by character varying(36),
    assigned_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE auth.user_roles OWNER TO wildnote_dev;

--
-- TOC entry 225 (class 1259 OID 25137)
-- Name: users; Type: TABLE; Schema: auth; Owner: wildnote_dev
--

CREATE TABLE auth.users (
    id character varying(36) DEFAULT (gen_random_uuid())::character varying NOT NULL,
    email character varying(255) NOT NULL,
    password_hash text,
    display_name character varying(150) NOT NULL,
    avatar_url text,
    is_active boolean DEFAULT true NOT NULL,
    is_verified boolean DEFAULT false NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    user_uuid uuid NOT NULL
);


ALTER TABLE auth.users OWNER TO wildnote_dev;

--
-- TOC entry 237 (class 1259 OID 25371)
-- Name: moderation_actions; Type: TABLE; Schema: biodiversity; Owner: postgres
--

CREATE TABLE biodiversity.moderation_actions (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    observation_id uuid NOT NULL,
    moderator_user_id uuid,
    action character varying(20) NOT NULL,
    reason text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE biodiversity.moderation_actions OWNER TO postgres;

--
-- TOC entry 236 (class 1259 OID 25353)
-- Name: observation_media; Type: TABLE; Schema: biodiversity; Owner: postgres
--

CREATE TABLE biodiversity.observation_media (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    observation_id uuid NOT NULL,
    object_key text NOT NULL,
    caption text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE biodiversity.observation_media OWNER TO postgres;

--
-- TOC entry 235 (class 1259 OID 25324)
-- Name: observations; Type: TABLE; Schema: biodiversity; Owner: postgres
--

CREATE TABLE biodiversity.observations (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    species_key character varying(120) NOT NULL,
    scan_id uuid,
    latitude numeric(9,6) NOT NULL,
    longitude numeric(9,6) NOT NULL,
    observed_at timestamp with time zone NOT NULL,
    notes text,
    visibility character varying(20) DEFAULT 'public'::character varying NOT NULL,
    status character varying(20) DEFAULT 'pending'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT observations_latitude_check CHECK (((latitude >= ('-90'::integer)::numeric) AND (latitude <= (90)::numeric))),
    CONSTRAINT observations_longitude_check CHECK (((longitude >= ('-180'::integer)::numeric) AND (longitude <= (180)::numeric)))
);


ALTER TABLE biodiversity.observations OWNER TO postgres;

--
-- TOC entry 233 (class 1259 OID 25293)
-- Name: species; Type: TABLE; Schema: biodiversity; Owner: postgres
--

CREATE TABLE biodiversity.species (
    species_key character varying(120) NOT NULL,
    common_name character varying(255) NOT NULL,
    scientific_name character varying(255),
    local_name character varying(255),
    color_description text,
    habitat_description text,
    distribution_description text,
    warning_text text,
    description text,
    conservation_status character varying(30),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE biodiversity.species OWNER TO postgres;

--
-- TOC entry 234 (class 1259 OID 25306)
-- Name: species_media; Type: TABLE; Schema: biodiversity; Owner: postgres
--

CREATE TABLE biodiversity.species_media (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    species_key character varying(120) NOT NULL,
    object_key text NOT NULL,
    alt_text text,
    photographer character varying(255),
    license_name character varying(100),
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE biodiversity.species_media OWNER TO postgres;

--
-- TOC entry 259 (class 1259 OID 26021)
-- Name: species_proposals; Type: TABLE; Schema: biodiversity; Owner: postgres
--

CREATE TABLE biodiversity.species_proposals (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    proposed_by character varying(36) NOT NULL,
    suggested_species_key character varying(120),
    common_name character varying(255) NOT NULL,
    scientific_name character varying(255),
    description text,
    habitat_description text,
    distribution_description text,
    status character varying(20) DEFAULT 'pending'::character varying NOT NULL,
    reviewed_by character varying(36),
    review_notes text,
    reviewed_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT species_proposals_status_check CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'approved'::character varying, 'rejected'::character varying])::text[])))
);


ALTER TABLE biodiversity.species_proposals OWNER TO postgres;

--
-- TOC entry 254 (class 1259 OID 25659)
-- Name: conversations; Type: TABLE; Schema: chatbot; Owner: postgres
--

CREATE TABLE chatbot.conversations (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    title character varying(200),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE chatbot.conversations OWNER TO postgres;

--
-- TOC entry 256 (class 1259 OID 25690)
-- Name: message_feedback; Type: TABLE; Schema: chatbot; Owner: postgres
--

CREATE TABLE chatbot.message_feedback (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    message_id uuid NOT NULL,
    user_id uuid,
    rating smallint NOT NULL,
    comment text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT message_feedback_rating_check CHECK ((rating = ANY (ARRAY['-1'::integer, 1])))
);


ALTER TABLE chatbot.message_feedback OWNER TO postgres;

--
-- TOC entry 255 (class 1259 OID 25670)
-- Name: messages; Type: TABLE; Schema: chatbot; Owner: postgres
--

CREATE TABLE chatbot.messages (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    conversation_id uuid NOT NULL,
    content text NOT NULL,
    role character varying(20) NOT NULL,
    model_name character varying(80),
    tokens_used integer,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT messages_role_check CHECK (((role)::text = ANY ((ARRAY['user'::character varying, 'assistant'::character varying, 'system'::character varying, 'tool'::character varying])::text[])))
);


ALTER TABLE chatbot.messages OWNER TO postgres;

--
-- TOC entry 249 (class 1259 OID 25582)
-- Name: badges; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.badges (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    code character varying(80) NOT NULL,
    name character varying(150) NOT NULL,
    description text,
    icon_object_key text,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE community.badges OWNER TO postgres;

--
-- TOC entry 253 (class 1259 OID 25642)
-- Name: challenge_participants; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.challenge_participants (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    challenge_id uuid NOT NULL,
    user_id uuid,
    status character varying(20) DEFAULT 'active'::character varying NOT NULL,
    joined_at timestamp with time zone DEFAULT now() NOT NULL,
    completed_at timestamp with time zone
);


ALTER TABLE community.challenge_participants OWNER TO postgres;

--
-- TOC entry 243 (class 1259 OID 25479)
-- Name: comments; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.comments (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    post_id uuid NOT NULL,
    author_user_id uuid,
    parent_comment_id uuid,
    body text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    status character varying(20) DEFAULT 'active'::character varying NOT NULL,
    moderation_reason text,
    moderated_by character varying(36),
    moderated_at timestamp with time zone
);


ALTER TABLE community.comments OWNER TO postgres;

--
-- TOC entry 252 (class 1259 OID 25624)
-- Name: conservation_challenges; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.conservation_challenges (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    title character varying(200) NOT NULL,
    description text,
    starts_at timestamp with time zone NOT NULL,
    ends_at timestamp with time zone NOT NULL,
    reward_xp integer DEFAULT 0 NOT NULL,
    status character varying(20) DEFAULT 'active'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    badge_code character varying(80)
);


ALTER TABLE community.conservation_challenges OWNER TO postgres;

--
-- TOC entry 258 (class 1259 OID 25988)
-- Name: content_reports; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.content_reports (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    reporter_user_id character varying(36) NOT NULL,
    subject_type character varying(20) NOT NULL,
    subject_id uuid NOT NULL,
    reason_code character varying(60) NOT NULL,
    details text,
    status character varying(20) DEFAULT 'open'::character varying NOT NULL,
    assigned_to character varying(36),
    resolution text,
    resolved_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT content_reports_status_check CHECK (((status)::text = ANY ((ARRAY['open'::character varying, 'in_review'::character varying, 'resolved'::character varying, 'dismissed'::character varying])::text[]))),
    CONSTRAINT content_reports_subject_type_check CHECK (((subject_type)::text = ANY ((ARRAY['post'::character varying, 'comment'::character varying])::text[])))
);


ALTER TABLE community.content_reports OWNER TO postgres;

--
-- TOC entry 248 (class 1259 OID 25566)
-- Name: event_participants; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.event_participants (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    event_id uuid NOT NULL,
    user_id uuid,
    participation_status character varying(20) NOT NULL,
    joined_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE community.event_participants OWNER TO postgres;

--
-- TOC entry 247 (class 1259 OID 25551)
-- Name: events; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.events (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    created_by_user_id uuid,
    title character varying(200) NOT NULL,
    description text,
    starts_at timestamp with time zone NOT NULL,
    ends_at timestamp with time zone,
    location_label character varying(255),
    status character varying(20) DEFAULT 'active'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE community.events OWNER TO postgres;

--
-- TOC entry 245 (class 1259 OID 25520)
-- Name: field_journals; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.field_journals (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    owner_user_id uuid,
    title character varying(200) NOT NULL,
    description text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE community.field_journals OWNER TO postgres;

--
-- TOC entry 246 (class 1259 OID 25534)
-- Name: journal_entries; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.journal_entries (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    journal_id uuid NOT NULL,
    observation_id uuid,
    scan_id uuid,
    species_key character varying(120),
    entry_text text,
    observed_at timestamp with time zone,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE community.journal_entries OWNER TO postgres;

--
-- TOC entry 264 (class 1259 OID 33298)
-- Name: level_thresholds; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.level_thresholds (
    level integer NOT NULL,
    xp_required integer NOT NULL,
    badge_code character varying(80)
);


ALTER TABLE community.level_thresholds OWNER TO postgres;

--
-- TOC entry 242 (class 1259 OID 25458)
-- Name: post_media; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.post_media (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    post_id uuid NOT NULL,
    object_key text NOT NULL,
    media_type character varying(20) NOT NULL,
    sort_order smallint DEFAULT 0 NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE community.post_media OWNER TO postgres;

--
-- TOC entry 244 (class 1259 OID 25504)
-- Name: post_reactions; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.post_reactions (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    post_id uuid NOT NULL,
    user_id uuid,
    reaction_type character varying(20) NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE community.post_reactions OWNER TO postgres;

--
-- TOC entry 241 (class 1259 OID 25440)
-- Name: posts; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.posts (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    author_user_id uuid,
    body text NOT NULL,
    visibility character varying(20) DEFAULT 'public'::character varying NOT NULL,
    status character varying(20) DEFAULT 'active'::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    moderation_reason text,
    moderated_by character varying(36),
    moderated_at timestamp with time zone
);


ALTER TABLE community.posts OWNER TO postgres;

--
-- TOC entry 262 (class 1259 OID 26108)
-- Name: support_ticket_messages; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.support_ticket_messages (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    ticket_id uuid NOT NULL,
    author_user_id character varying(36),
    is_staff boolean DEFAULT false NOT NULL,
    body text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE community.support_ticket_messages OWNER TO postgres;

--
-- TOC entry 261 (class 1259 OID 26077)
-- Name: support_tickets; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.support_tickets (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id character varying(36) NOT NULL,
    subject character varying(255) NOT NULL,
    message text NOT NULL,
    category character varying(50) DEFAULT 'other'::character varying NOT NULL,
    status character varying(20) DEFAULT 'open'::character varying NOT NULL,
    assigned_to character varying(36),
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT support_tickets_status_check CHECK (((status)::text = ANY ((ARRAY['open'::character varying, 'in_progress'::character varying, 'resolved'::character varying, 'closed'::character varying])::text[])))
);


ALTER TABLE community.support_tickets OWNER TO postgres;

--
-- TOC entry 250 (class 1259 OID 25597)
-- Name: user_badges; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.user_badges (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    badge_id uuid NOT NULL,
    user_id uuid,
    awarded_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE community.user_badges OWNER TO postgres;

--
-- TOC entry 263 (class 1259 OID 33285)
-- Name: user_xp; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.user_xp (
    user_id uuid NOT NULL,
    total_xp integer DEFAULT 0 NOT NULL,
    level integer DEFAULT 1 NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT user_xp_total_xp_check CHECK ((total_xp >= 0))
);


ALTER TABLE community.user_xp OWNER TO postgres;

--
-- TOC entry 251 (class 1259 OID 25612)
-- Name: xp_transactions; Type: TABLE; Schema: community; Owner: postgres
--

CREATE TABLE community.xp_transactions (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    points integer NOT NULL,
    reason_code character varying(80) NOT NULL,
    source_type character varying(40),
    source_id uuid,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    CONSTRAINT xp_transactions_points_check CHECK ((points <> 0))
);


ALTER TABLE community.xp_transactions OWNER TO postgres;

--
-- TOC entry 265 (class 1259 OID 33306)
-- Name: v_leaderboard_top; Type: VIEW; Schema: community; Owner: postgres
--

CREATE VIEW community.v_leaderboard_top AS
 SELECT t.user_id,
    COALESCE(u.display_name, 'Unknown'::character varying) AS display_name,
    (COALESCE(sum(t.points), (0)::bigint))::integer AS total_xp,
    dense_rank() OVER (ORDER BY COALESCE(sum(t.points), (0)::bigint) DESC, t.user_id) AS rank
   FROM (community.xp_transactions t
     LEFT JOIN auth.users u ON (((u.id)::text = (t.user_id)::text)))
  GROUP BY t.user_id, u.display_name;


ALTER VIEW community.v_leaderboard_top OWNER TO postgres;

--
-- TOC entry 5244 (class 2606 OID 25434)
-- Name: scan_feedback scan_feedback_pkey; Type: CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scan_feedback
    ADD CONSTRAINT scan_feedback_pkey PRIMARY KEY (id);


--
-- TOC entry 5239 (class 2606 OID 25416)
-- Name: scan_predictions scan_predictions_pkey; Type: CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scan_predictions
    ADD CONSTRAINT scan_predictions_pkey PRIMARY KEY (id);


--
-- TOC entry 5234 (class 2606 OID 25404)
-- Name: scans scans_pkey; Type: CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scans
    ADD CONSTRAINT scans_pkey PRIMARY KEY (id);


--
-- TOC entry 5320 (class 2606 OID 26064)
-- Name: admin_audit_log admin_audit_log_pkey; Type: CONSTRAINT; Schema: auth; Owner: postgres
--

ALTER TABLE ONLY auth.admin_audit_log
    ADD CONSTRAINT admin_audit_log_pkey PRIMARY KEY (id);


--
-- TOC entry 5202 (class 2606 OID 25245)
-- Name: oauth_accounts oauth_accounts_pkey; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.oauth_accounts
    ADD CONSTRAINT oauth_accounts_pkey PRIMARY KEY (id);


--
-- TOC entry 5311 (class 2606 OID 25778)
-- Name: otp_codes otp_codes_pkey; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.otp_codes
    ADD CONSTRAINT otp_codes_pkey PRIMARY KEY (email, purpose);


--
-- TOC entry 5211 (class 2606 OID 25285)
-- Name: password_reset_tokens password_reset_tokens_pkey; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.password_reset_tokens
    ADD CONSTRAINT password_reset_tokens_pkey PRIMARY KEY (id);


--
-- TOC entry 5213 (class 2606 OID 25287)
-- Name: password_reset_tokens password_reset_tokens_token_hash_key; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.password_reset_tokens
    ADD CONSTRAINT password_reset_tokens_token_hash_key UNIQUE (token_hash);


--
-- TOC entry 5190 (class 2606 OID 25189)
-- Name: permissions permissions_code_key; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.permissions
    ADD CONSTRAINT permissions_code_key UNIQUE (code);


--
-- TOC entry 5192 (class 2606 OID 25187)
-- Name: permissions permissions_pkey; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.permissions
    ADD CONSTRAINT permissions_pkey PRIMARY KEY (id);


--
-- TOC entry 5206 (class 2606 OID 25264)
-- Name: refresh_tokens refresh_tokens_pkey; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.refresh_tokens
    ADD CONSTRAINT refresh_tokens_pkey PRIMARY KEY (id);


--
-- TOC entry 5208 (class 2606 OID 25266)
-- Name: refresh_tokens refresh_tokens_token_hash_key; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.refresh_tokens
    ADD CONSTRAINT refresh_tokens_token_hash_key UNIQUE (token_hash);


--
-- TOC entry 5199 (class 2606 OID 25808)
-- Name: role_permissions role_permissions_pkey; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.role_permissions
    ADD CONSTRAINT role_permissions_pkey PRIMARY KEY (role_id, permission_id);


--
-- TOC entry 5186 (class 2606 OID 25174)
-- Name: roles roles_code_key; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.roles
    ADD CONSTRAINT roles_code_key UNIQUE (code);


--
-- TOC entry 5188 (class 2606 OID 25817)
-- Name: roles roles_pkey; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.roles
    ADD CONSTRAINT roles_pkey PRIMARY KEY (id);


--
-- TOC entry 5180 (class 2606 OID 33313)
-- Name: users uq_auth_users_user_uuid; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.users
    ADD CONSTRAINT uq_auth_users_user_uuid UNIQUE (user_uuid);


--
-- TOC entry 5196 (class 2606 OID 25836)
-- Name: user_roles user_roles_pkey; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.user_roles
    ADD CONSTRAINT user_roles_pkey PRIMARY KEY (user_id, role_id);


--
-- TOC entry 5182 (class 2606 OID 25157)
-- Name: users users_email_key; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- TOC entry 5184 (class 2606 OID 25854)
-- Name: users users_pkey; Type: CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- TOC entry 5230 (class 2606 OID 25384)
-- Name: moderation_actions moderation_actions_pkey; Type: CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.moderation_actions
    ADD CONSTRAINT moderation_actions_pkey PRIMARY KEY (id);


--
-- TOC entry 5226 (class 2606 OID 25365)
-- Name: observation_media observation_media_pkey; Type: CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.observation_media
    ADD CONSTRAINT observation_media_pkey PRIMARY KEY (id);


--
-- TOC entry 5223 (class 2606 OID 25347)
-- Name: observations observations_pkey; Type: CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.observations
    ADD CONSTRAINT observations_pkey PRIMARY KEY (id);


--
-- TOC entry 5218 (class 2606 OID 25318)
-- Name: species_media species_media_pkey; Type: CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.species_media
    ADD CONSTRAINT species_media_pkey PRIMARY KEY (id);


--
-- TOC entry 5215 (class 2606 OID 25305)
-- Name: species species_pkey; Type: CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.species
    ADD CONSTRAINT species_pkey PRIMARY KEY (species_key);


--
-- TOC entry 5318 (class 2606 OID 26038)
-- Name: species_proposals species_proposals_pkey; Type: CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.species_proposals
    ADD CONSTRAINT species_proposals_pkey PRIMARY KEY (id);


--
-- TOC entry 5301 (class 2606 OID 25669)
-- Name: conversations conversations_pkey; Type: CONSTRAINT; Schema: chatbot; Owner: postgres
--

ALTER TABLE ONLY chatbot.conversations
    ADD CONSTRAINT conversations_pkey PRIMARY KEY (id);


--
-- TOC entry 5309 (class 2606 OID 25703)
-- Name: message_feedback message_feedback_pkey; Type: CONSTRAINT; Schema: chatbot; Owner: postgres
--

ALTER TABLE ONLY chatbot.message_feedback
    ADD CONSTRAINT message_feedback_pkey PRIMARY KEY (id);


--
-- TOC entry 5305 (class 2606 OID 25684)
-- Name: messages messages_pkey; Type: CONSTRAINT; Schema: chatbot; Owner: postgres
--

ALTER TABLE ONLY chatbot.messages
    ADD CONSTRAINT messages_pkey PRIMARY KEY (id);


--
-- TOC entry 5281 (class 2606 OID 25596)
-- Name: badges badges_code_key; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.badges
    ADD CONSTRAINT badges_code_key UNIQUE (code);


--
-- TOC entry 5283 (class 2606 OID 25594)
-- Name: badges badges_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.badges
    ADD CONSTRAINT badges_pkey PRIMARY KEY (id);


--
-- TOC entry 5296 (class 2606 OID 25653)
-- Name: challenge_participants challenge_participants_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.challenge_participants
    ADD CONSTRAINT challenge_participants_pkey PRIMARY KEY (id);


--
-- TOC entry 5253 (class 2606 OID 25493)
-- Name: comments comments_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.comments
    ADD CONSTRAINT comments_pkey PRIMARY KEY (id);


--
-- TOC entry 5294 (class 2606 OID 25641)
-- Name: conservation_challenges conservation_challenges_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.conservation_challenges
    ADD CONSTRAINT conservation_challenges_pkey PRIMARY KEY (id);


--
-- TOC entry 5313 (class 2606 OID 26008)
-- Name: content_reports content_reports_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.content_reports
    ADD CONSTRAINT content_reports_pkey PRIMARY KEY (id);


--
-- TOC entry 5276 (class 2606 OID 25576)
-- Name: event_participants event_participants_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.event_participants
    ADD CONSTRAINT event_participants_pkey PRIMARY KEY (id);


--
-- TOC entry 5273 (class 2606 OID 25565)
-- Name: events events_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.events
    ADD CONSTRAINT events_pkey PRIMARY KEY (id);


--
-- TOC entry 5264 (class 2606 OID 25533)
-- Name: field_journals field_journals_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.field_journals
    ADD CONSTRAINT field_journals_pkey PRIMARY KEY (id);


--
-- TOC entry 5271 (class 2606 OID 25545)
-- Name: journal_entries journal_entries_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.journal_entries
    ADD CONSTRAINT journal_entries_pkey PRIMARY KEY (id);


--
-- TOC entry 5332 (class 2606 OID 33304)
-- Name: level_thresholds level_thresholds_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.level_thresholds
    ADD CONSTRAINT level_thresholds_pkey PRIMARY KEY (level);


--
-- TOC entry 5251 (class 2606 OID 25473)
-- Name: post_media post_media_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.post_media
    ADD CONSTRAINT post_media_pkey PRIMARY KEY (id);


--
-- TOC entry 5261 (class 2606 OID 25514)
-- Name: post_reactions post_reactions_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.post_reactions
    ADD CONSTRAINT post_reactions_pkey PRIMARY KEY (id);


--
-- TOC entry 5248 (class 2606 OID 25457)
-- Name: posts posts_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.posts
    ADD CONSTRAINT posts_pkey PRIMARY KEY (id);


--
-- TOC entry 5328 (class 2606 OID 26122)
-- Name: support_ticket_messages support_ticket_messages_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.support_ticket_messages
    ADD CONSTRAINT support_ticket_messages_pkey PRIMARY KEY (id);


--
-- TOC entry 5325 (class 2606 OID 26097)
-- Name: support_tickets support_tickets_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.support_tickets
    ADD CONSTRAINT support_tickets_pkey PRIMARY KEY (id);


--
-- TOC entry 5288 (class 2606 OID 25606)
-- Name: user_badges user_badges_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.user_badges
    ADD CONSTRAINT user_badges_pkey PRIMARY KEY (id);


--
-- TOC entry 5330 (class 2606 OID 33297)
-- Name: user_xp user_xp_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.user_xp
    ADD CONSTRAINT user_xp_pkey PRIMARY KEY (user_id);


--
-- TOC entry 5292 (class 2606 OID 25623)
-- Name: xp_transactions xp_transactions_pkey; Type: CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.xp_transactions
    ADD CONSTRAINT xp_transactions_pkey PRIMARY KEY (id);


--
-- TOC entry 5235 (class 1259 OID 25751)
-- Name: idx_ai_prediction_score_order; Type: INDEX; Schema: ai_vision; Owner: postgres
--

CREATE INDEX idx_ai_prediction_score_order ON ai_vision.scan_predictions USING btree (scan_id, similarity_score DESC, id);


--
-- TOC entry 5240 (class 1259 OID 25725)
-- Name: idx_scan_feedback_correct_species_key; Type: INDEX; Schema: ai_vision; Owner: postgres
--

CREATE INDEX idx_scan_feedback_correct_species_key ON ai_vision.scan_feedback USING btree (correct_species_key);


--
-- TOC entry 5241 (class 1259 OID 25723)
-- Name: idx_scan_feedback_scan_id; Type: INDEX; Schema: ai_vision; Owner: postgres
--

CREATE INDEX idx_scan_feedback_scan_id ON ai_vision.scan_feedback USING btree (scan_id);


--
-- TOC entry 5242 (class 1259 OID 25724)
-- Name: idx_scan_feedback_user_id; Type: INDEX; Schema: ai_vision; Owner: postgres
--

CREATE INDEX idx_scan_feedback_user_id ON ai_vision.scan_feedback USING btree (user_id);


--
-- TOC entry 5236 (class 1259 OID 25721)
-- Name: idx_scan_predictions_scan_id; Type: INDEX; Schema: ai_vision; Owner: postgres
--

CREATE INDEX idx_scan_predictions_scan_id ON ai_vision.scan_predictions USING btree (scan_id);


--
-- TOC entry 5237 (class 1259 OID 25722)
-- Name: idx_scan_predictions_species_key; Type: INDEX; Schema: ai_vision; Owner: postgres
--

CREATE INDEX idx_scan_predictions_species_key ON ai_vision.scan_predictions USING btree (species_key);


--
-- TOC entry 5231 (class 1259 OID 25720)
-- Name: idx_scans_selected_species_key; Type: INDEX; Schema: ai_vision; Owner: postgres
--

CREATE INDEX idx_scans_selected_species_key ON ai_vision.scans USING btree (selected_species_key);


--
-- TOC entry 5232 (class 1259 OID 25719)
-- Name: idx_scans_user_id; Type: INDEX; Schema: ai_vision; Owner: postgres
--

CREATE INDEX idx_scans_user_id ON ai_vision.scans USING btree (user_id);


--
-- TOC entry 5321 (class 1259 OID 26075)
-- Name: idx_admin_audit_actor_created; Type: INDEX; Schema: auth; Owner: postgres
--

CREATE INDEX idx_admin_audit_actor_created ON auth.admin_audit_log USING btree (actor_user_id, created_at DESC);


--
-- TOC entry 5197 (class 1259 OID 25233)
-- Name: idx_auth_role_permissions_permission_id; Type: INDEX; Schema: auth; Owner: wildnote_dev
--

CREATE INDEX idx_auth_role_permissions_permission_id ON auth.role_permissions USING btree (permission_id);


--
-- TOC entry 5193 (class 1259 OID 25845)
-- Name: idx_auth_user_roles_assigned_by; Type: INDEX; Schema: auth; Owner: wildnote_dev
--

CREATE INDEX idx_auth_user_roles_assigned_by ON auth.user_roles USING btree (assigned_by);


--
-- TOC entry 5194 (class 1259 OID 25837)
-- Name: idx_auth_user_roles_role_id; Type: INDEX; Schema: auth; Owner: wildnote_dev
--

CREATE INDEX idx_auth_user_roles_role_id ON auth.user_roles USING btree (role_id);


--
-- TOC entry 5200 (class 1259 OID 25779)
-- Name: idx_oauth_accounts_user_id; Type: INDEX; Schema: auth; Owner: wildnote_dev
--

CREATE INDEX idx_oauth_accounts_user_id ON auth.oauth_accounts USING btree (user_id);


--
-- TOC entry 5209 (class 1259 OID 25787)
-- Name: idx_password_reset_tokens_user_id; Type: INDEX; Schema: auth; Owner: wildnote_dev
--

CREATE INDEX idx_password_reset_tokens_user_id ON auth.password_reset_tokens USING btree (user_id);


--
-- TOC entry 5204 (class 1259 OID 25797)
-- Name: idx_refresh_tokens_user_id; Type: INDEX; Schema: auth; Owner: wildnote_dev
--

CREATE INDEX idx_refresh_tokens_user_id ON auth.refresh_tokens USING btree (user_id);


--
-- TOC entry 5203 (class 1259 OID 25750)
-- Name: uq_auth_oauth_provider_subject; Type: INDEX; Schema: auth; Owner: wildnote_dev
--

CREATE UNIQUE INDEX uq_auth_oauth_provider_subject ON auth.oauth_accounts USING btree (provider, provider_subject);


--
-- TOC entry 5227 (class 1259 OID 25718)
-- Name: idx_moderation_actions_moderator_user_id; Type: INDEX; Schema: biodiversity; Owner: postgres
--

CREATE INDEX idx_moderation_actions_moderator_user_id ON biodiversity.moderation_actions USING btree (moderator_user_id);


--
-- TOC entry 5228 (class 1259 OID 25717)
-- Name: idx_moderation_actions_observation_id; Type: INDEX; Schema: biodiversity; Owner: postgres
--

CREATE INDEX idx_moderation_actions_observation_id ON biodiversity.moderation_actions USING btree (observation_id);


--
-- TOC entry 5224 (class 1259 OID 25716)
-- Name: idx_observation_media_observation_id; Type: INDEX; Schema: biodiversity; Owner: postgres
--

CREATE INDEX idx_observation_media_observation_id ON biodiversity.observation_media USING btree (observation_id);


--
-- TOC entry 5219 (class 1259 OID 25715)
-- Name: idx_observations_scan_id; Type: INDEX; Schema: biodiversity; Owner: postgres
--

CREATE INDEX idx_observations_scan_id ON biodiversity.observations USING btree (scan_id);


--
-- TOC entry 5220 (class 1259 OID 25714)
-- Name: idx_observations_species_key; Type: INDEX; Schema: biodiversity; Owner: postgres
--

CREATE INDEX idx_observations_species_key ON biodiversity.observations USING btree (species_key);


--
-- TOC entry 5221 (class 1259 OID 25713)
-- Name: idx_observations_user_id; Type: INDEX; Schema: biodiversity; Owner: postgres
--

CREATE INDEX idx_observations_user_id ON biodiversity.observations USING btree (user_id);


--
-- TOC entry 5216 (class 1259 OID 25712)
-- Name: idx_species_media_species_key; Type: INDEX; Schema: biodiversity; Owner: postgres
--

CREATE INDEX idx_species_media_species_key ON biodiversity.species_media USING btree (species_key);


--
-- TOC entry 5316 (class 1259 OID 26049)
-- Name: idx_species_proposals_status_created; Type: INDEX; Schema: biodiversity; Owner: postgres
--

CREATE INDEX idx_species_proposals_status_created ON biodiversity.species_proposals USING btree (status, created_at DESC);


--
-- TOC entry 5302 (class 1259 OID 25746)
-- Name: idx_conversations_user_id; Type: INDEX; Schema: chatbot; Owner: postgres
--

CREATE INDEX idx_conversations_user_id ON chatbot.conversations USING btree (user_id);


--
-- TOC entry 5306 (class 1259 OID 25748)
-- Name: idx_message_feedback_message_id; Type: INDEX; Schema: chatbot; Owner: postgres
--

CREATE INDEX idx_message_feedback_message_id ON chatbot.message_feedback USING btree (message_id);


--
-- TOC entry 5307 (class 1259 OID 25749)
-- Name: idx_message_feedback_user_id; Type: INDEX; Schema: chatbot; Owner: postgres
--

CREATE INDEX idx_message_feedback_user_id ON chatbot.message_feedback USING btree (user_id);


--
-- TOC entry 5303 (class 1259 OID 25747)
-- Name: idx_messages_conversation_id; Type: INDEX; Schema: chatbot; Owner: postgres
--

CREATE INDEX idx_messages_conversation_id ON chatbot.messages USING btree (conversation_id);


--
-- TOC entry 5297 (class 1259 OID 25744)
-- Name: idx_challenge_participants_challenge_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_challenge_participants_challenge_id ON community.challenge_participants USING btree (challenge_id);


--
-- TOC entry 5298 (class 1259 OID 25745)
-- Name: idx_challenge_participants_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_challenge_participants_user_id ON community.challenge_participants USING btree (user_id);


--
-- TOC entry 5254 (class 1259 OID 25729)
-- Name: idx_comments_author_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_comments_author_user_id ON community.comments USING btree (author_user_id);


--
-- TOC entry 5255 (class 1259 OID 25730)
-- Name: idx_comments_parent_comment_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_comments_parent_comment_id ON community.comments USING btree (parent_comment_id);


--
-- TOC entry 5256 (class 1259 OID 25728)
-- Name: idx_comments_post_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_comments_post_id ON community.comments USING btree (post_id);


--
-- TOC entry 5257 (class 1259 OID 25987)
-- Name: idx_comments_status_created_at; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_comments_status_created_at ON community.comments USING btree (status, created_at DESC);


--
-- TOC entry 5314 (class 1259 OID 26019)
-- Name: idx_content_reports_status_created; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_content_reports_status_created ON community.content_reports USING btree (status, created_at DESC);


--
-- TOC entry 5315 (class 1259 OID 26020)
-- Name: idx_content_reports_subject; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_content_reports_subject ON community.content_reports USING btree (subject_type, subject_id);


--
-- TOC entry 5277 (class 1259 OID 25739)
-- Name: idx_event_participants_event_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_event_participants_event_id ON community.event_participants USING btree (event_id);


--
-- TOC entry 5278 (class 1259 OID 25740)
-- Name: idx_event_participants_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_event_participants_user_id ON community.event_participants USING btree (user_id);


--
-- TOC entry 5274 (class 1259 OID 25738)
-- Name: idx_events_created_by_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_events_created_by_user_id ON community.events USING btree (created_by_user_id);


--
-- TOC entry 5265 (class 1259 OID 25733)
-- Name: idx_field_journals_owner_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_field_journals_owner_user_id ON community.field_journals USING btree (owner_user_id);


--
-- TOC entry 5266 (class 1259 OID 25734)
-- Name: idx_journal_entries_journal_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_journal_entries_journal_id ON community.journal_entries USING btree (journal_id);


--
-- TOC entry 5267 (class 1259 OID 25735)
-- Name: idx_journal_entries_observation_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_journal_entries_observation_id ON community.journal_entries USING btree (observation_id);


--
-- TOC entry 5268 (class 1259 OID 25736)
-- Name: idx_journal_entries_scan_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_journal_entries_scan_id ON community.journal_entries USING btree (scan_id);


--
-- TOC entry 5269 (class 1259 OID 25737)
-- Name: idx_journal_entries_species_key; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_journal_entries_species_key ON community.journal_entries USING btree (species_key);


--
-- TOC entry 5249 (class 1259 OID 25727)
-- Name: idx_post_media_post_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_post_media_post_id ON community.post_media USING btree (post_id);


--
-- TOC entry 5258 (class 1259 OID 25731)
-- Name: idx_post_reactions_post_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_post_reactions_post_id ON community.post_reactions USING btree (post_id);


--
-- TOC entry 5259 (class 1259 OID 25732)
-- Name: idx_post_reactions_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_post_reactions_user_id ON community.post_reactions USING btree (user_id);


--
-- TOC entry 5245 (class 1259 OID 25726)
-- Name: idx_posts_author_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_posts_author_user_id ON community.posts USING btree (author_user_id);


--
-- TOC entry 5246 (class 1259 OID 25979)
-- Name: idx_posts_status_created_at; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_posts_status_created_at ON community.posts USING btree (status, created_at DESC);


--
-- TOC entry 5326 (class 1259 OID 26135)
-- Name: idx_support_ticket_messages_ticket; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_support_ticket_messages_ticket ON community.support_ticket_messages USING btree (ticket_id, created_at);


--
-- TOC entry 5322 (class 1259 OID 26133)
-- Name: idx_support_tickets_status_created_at; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_support_tickets_status_created_at ON community.support_tickets USING btree (status, created_at DESC);


--
-- TOC entry 5323 (class 1259 OID 26134)
-- Name: idx_support_tickets_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_support_tickets_user_id ON community.support_tickets USING btree (user_id);


--
-- TOC entry 5284 (class 1259 OID 25741)
-- Name: idx_user_badges_badge_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_user_badges_badge_id ON community.user_badges USING btree (badge_id);


--
-- TOC entry 5285 (class 1259 OID 25742)
-- Name: idx_user_badges_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_user_badges_user_id ON community.user_badges USING btree (user_id);


--
-- TOC entry 5289 (class 1259 OID 25743)
-- Name: idx_xp_transactions_user_id; Type: INDEX; Schema: community; Owner: postgres
--

CREATE INDEX idx_xp_transactions_user_id ON community.xp_transactions USING btree (user_id);


--
-- TOC entry 5299 (class 1259 OID 25754)
-- Name: uq_community_challenge_user; Type: INDEX; Schema: community; Owner: postgres
--

CREATE UNIQUE INDEX uq_community_challenge_user ON community.challenge_participants USING btree (challenge_id, user_id);


--
-- TOC entry 5279 (class 1259 OID 25753)
-- Name: uq_community_event_user; Type: INDEX; Schema: community; Owner: postgres
--

CREATE UNIQUE INDEX uq_community_event_user ON community.event_participants USING btree (event_id, user_id);


--
-- TOC entry 5262 (class 1259 OID 25755)
-- Name: uq_community_post_user_reaction; Type: INDEX; Schema: community; Owner: postgres
--

CREATE UNIQUE INDEX uq_community_post_user_reaction ON community.post_reactions USING btree (post_id, user_id, reaction_type);


--
-- TOC entry 5286 (class 1259 OID 25752)
-- Name: uq_community_user_badge; Type: INDEX; Schema: community; Owner: postgres
--

CREATE UNIQUE INDEX uq_community_user_badge ON community.user_badges USING btree (user_id, badge_id);


--
-- TOC entry 5290 (class 1259 OID 33305)
-- Name: ux_xp_transactions_dedupe; Type: INDEX; Schema: community; Owner: postgres
--

CREATE UNIQUE INDEX ux_xp_transactions_dedupe ON community.xp_transactions USING btree (user_id, source_type, source_id) WHERE (source_id IS NOT NULL);


--
-- TOC entry 5396 (class 2620 OID 33317)
-- Name: users trg_auth_users_init_xp; Type: TRIGGER; Schema: auth; Owner: wildnote_dev
--

CREATE TRIGGER trg_auth_users_init_xp AFTER INSERT ON auth.users FOR EACH ROW EXECUTE FUNCTION auth.fn_init_user_xp();


--
-- TOC entry 5397 (class 2620 OID 33315)
-- Name: users trg_auth_users_sync_uuid; Type: TRIGGER; Schema: auth; Owner: wildnote_dev
--

CREATE TRIGGER trg_auth_users_sync_uuid BEFORE INSERT OR UPDATE OF id ON auth.users FOR EACH ROW EXECUTE FUNCTION auth.fn_sync_user_uuid();


--
-- TOC entry 5353 (class 2606 OID 33349)
-- Name: scan_feedback scan_feedback_correct_species_key_fkey; Type: FK CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scan_feedback
    ADD CONSTRAINT scan_feedback_correct_species_key_fkey FOREIGN KEY (correct_species_key) REFERENCES biodiversity.species(species_key) ON DELETE SET NULL;


--
-- TOC entry 5354 (class 2606 OID 33484)
-- Name: scan_feedback scan_feedback_scan_id_fkey; Type: FK CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scan_feedback
    ADD CONSTRAINT scan_feedback_scan_id_fkey FOREIGN KEY (scan_id) REFERENCES ai_vision.scans(id) ON DELETE CASCADE;


--
-- TOC entry 5355 (class 2606 OID 33344)
-- Name: scan_feedback scan_feedback_user_id_fkey; Type: FK CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scan_feedback
    ADD CONSTRAINT scan_feedback_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE SET NULL;


--
-- TOC entry 5351 (class 2606 OID 33479)
-- Name: scan_predictions scan_predictions_scan_id_fkey; Type: FK CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scan_predictions
    ADD CONSTRAINT scan_predictions_scan_id_fkey FOREIGN KEY (scan_id) REFERENCES ai_vision.scans(id) ON DELETE CASCADE;


--
-- TOC entry 5352 (class 2606 OID 33339)
-- Name: scan_predictions scan_predictions_species_key_fkey; Type: FK CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scan_predictions
    ADD CONSTRAINT scan_predictions_species_key_fkey FOREIGN KEY (species_key) REFERENCES biodiversity.species(species_key) ON DELETE SET NULL;


--
-- TOC entry 5349 (class 2606 OID 33334)
-- Name: scans scans_selected_species_key_fkey; Type: FK CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scans
    ADD CONSTRAINT scans_selected_species_key_fkey FOREIGN KEY (selected_species_key) REFERENCES biodiversity.species(species_key) ON DELETE SET NULL;


--
-- TOC entry 5350 (class 2606 OID 33329)
-- Name: scans scans_user_id_fkey; Type: FK CONSTRAINT; Schema: ai_vision; Owner: postgres
--

ALTER TABLE ONLY ai_vision.scans
    ADD CONSTRAINT scans_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE SET NULL;


--
-- TOC entry 5388 (class 2606 OID 33459)
-- Name: admin_audit_log admin_audit_log_actor_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: postgres
--

ALTER TABLE ONLY auth.admin_audit_log
    ADD CONSTRAINT admin_audit_log_actor_user_id_fkey FOREIGN KEY (actor_user_id) REFERENCES auth.users(id) ON DELETE SET NULL;


--
-- TOC entry 5389 (class 2606 OID 26070)
-- Name: admin_audit_log admin_audit_log_target_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: postgres
--

ALTER TABLE ONLY auth.admin_audit_log
    ADD CONSTRAINT admin_audit_log_target_user_id_fkey FOREIGN KEY (target_user_id) REFERENCES auth.users(id) ON DELETE SET NULL;


--
-- TOC entry 5338 (class 2606 OID 33539)
-- Name: oauth_accounts oauth_accounts_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.oauth_accounts
    ADD CONSTRAINT oauth_accounts_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- TOC entry 5383 (class 2606 OID 33319)
-- Name: otp_codes otp_codes_email_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.otp_codes
    ADD CONSTRAINT otp_codes_email_fkey FOREIGN KEY (email) REFERENCES auth.users(email) ON UPDATE CASCADE ON DELETE CASCADE;


--
-- TOC entry 5341 (class 2606 OID 33549)
-- Name: password_reset_tokens password_reset_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.password_reset_tokens
    ADD CONSTRAINT password_reset_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- TOC entry 5339 (class 2606 OID 33454)
-- Name: refresh_tokens refresh_tokens_replaced_by_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.refresh_tokens
    ADD CONSTRAINT refresh_tokens_replaced_by_fkey FOREIGN KEY (replaced_by) REFERENCES auth.refresh_tokens(id) ON DELETE SET NULL DEFERRABLE INITIALLY DEFERRED;


--
-- TOC entry 5340 (class 2606 OID 33544)
-- Name: refresh_tokens refresh_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.refresh_tokens
    ADD CONSTRAINT refresh_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- TOC entry 5336 (class 2606 OID 25226)
-- Name: role_permissions role_permissions_permission_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.role_permissions
    ADD CONSTRAINT role_permissions_permission_id_fkey FOREIGN KEY (permission_id) REFERENCES auth.permissions(id) ON DELETE CASCADE;


--
-- TOC entry 5337 (class 2606 OID 25954)
-- Name: role_permissions role_permissions_role_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.role_permissions
    ADD CONSTRAINT role_permissions_role_id_fkey FOREIGN KEY (role_id) REFERENCES auth.roles(id) ON DELETE CASCADE;


--
-- TOC entry 5333 (class 2606 OID 25949)
-- Name: user_roles user_roles_assigned_by_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.user_roles
    ADD CONSTRAINT user_roles_assigned_by_fkey FOREIGN KEY (assigned_by) REFERENCES auth.users(id) ON DELETE SET NULL;


--
-- TOC entry 5334 (class 2606 OID 25944)
-- Name: user_roles user_roles_role_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.user_roles
    ADD CONSTRAINT user_roles_role_id_fkey FOREIGN KEY (role_id) REFERENCES auth.roles(id) ON DELETE RESTRICT;


--
-- TOC entry 5335 (class 2606 OID 25939)
-- Name: user_roles user_roles_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: wildnote_dev
--

ALTER TABLE ONLY auth.user_roles
    ADD CONSTRAINT user_roles_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- TOC entry 5347 (class 2606 OID 33464)
-- Name: moderation_actions moderation_actions_moderator_user_id_fkey; Type: FK CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.moderation_actions
    ADD CONSTRAINT moderation_actions_moderator_user_id_fkey FOREIGN KEY (moderator_user_id) REFERENCES auth.users(user_uuid) ON DELETE SET NULL;


--
-- TOC entry 5348 (class 2606 OID 33469)
-- Name: moderation_actions moderation_actions_observation_id_fkey; Type: FK CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.moderation_actions
    ADD CONSTRAINT moderation_actions_observation_id_fkey FOREIGN KEY (observation_id) REFERENCES biodiversity.observations(id) ON DELETE CASCADE;


--
-- TOC entry 5346 (class 2606 OID 33474)
-- Name: observation_media observation_media_observation_id_fkey; Type: FK CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.observation_media
    ADD CONSTRAINT observation_media_observation_id_fkey FOREIGN KEY (observation_id) REFERENCES biodiversity.observations(id) ON DELETE CASCADE;


--
-- TOC entry 5343 (class 2606 OID 33359)
-- Name: observations observations_scan_id_fkey; Type: FK CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.observations
    ADD CONSTRAINT observations_scan_id_fkey FOREIGN KEY (scan_id) REFERENCES ai_vision.scans(id) ON DELETE SET NULL;


--
-- TOC entry 5344 (class 2606 OID 25348)
-- Name: observations observations_species_key_fkey; Type: FK CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.observations
    ADD CONSTRAINT observations_species_key_fkey FOREIGN KEY (species_key) REFERENCES biodiversity.species(species_key);


--
-- TOC entry 5345 (class 2606 OID 33354)
-- Name: observations observations_user_id_fkey; Type: FK CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.observations
    ADD CONSTRAINT observations_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE CASCADE;


--
-- TOC entry 5342 (class 2606 OID 25319)
-- Name: species_media species_media_species_key_fkey; Type: FK CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.species_media
    ADD CONSTRAINT species_media_species_key_fkey FOREIGN KEY (species_key) REFERENCES biodiversity.species(species_key);


--
-- TOC entry 5386 (class 2606 OID 26039)
-- Name: species_proposals species_proposals_proposed_by_fkey; Type: FK CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.species_proposals
    ADD CONSTRAINT species_proposals_proposed_by_fkey FOREIGN KEY (proposed_by) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- TOC entry 5387 (class 2606 OID 26044)
-- Name: species_proposals species_proposals_reviewed_by_fkey; Type: FK CONSTRAINT; Schema: biodiversity; Owner: postgres
--

ALTER TABLE ONLY biodiversity.species_proposals
    ADD CONSTRAINT species_proposals_reviewed_by_fkey FOREIGN KEY (reviewed_by) REFERENCES auth.users(id) ON DELETE SET NULL;


--
-- TOC entry 5379 (class 2606 OID 33369)
-- Name: conversations conversations_user_id_fkey; Type: FK CONSTRAINT; Schema: chatbot; Owner: postgres
--

ALTER TABLE ONLY chatbot.conversations
    ADD CONSTRAINT conversations_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE CASCADE;


--
-- TOC entry 5381 (class 2606 OID 33534)
-- Name: message_feedback message_feedback_message_id_fkey; Type: FK CONSTRAINT; Schema: chatbot; Owner: postgres
--

ALTER TABLE ONLY chatbot.message_feedback
    ADD CONSTRAINT message_feedback_message_id_fkey FOREIGN KEY (message_id) REFERENCES chatbot.messages(id) ON DELETE CASCADE;


--
-- TOC entry 5382 (class 2606 OID 33374)
-- Name: message_feedback message_feedback_user_id_fkey; Type: FK CONSTRAINT; Schema: chatbot; Owner: postgres
--

ALTER TABLE ONLY chatbot.message_feedback
    ADD CONSTRAINT message_feedback_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE SET NULL;


--
-- TOC entry 5380 (class 2606 OID 33529)
-- Name: messages messages_conversation_id_fkey; Type: FK CONSTRAINT; Schema: chatbot; Owner: postgres
--

ALTER TABLE ONLY chatbot.messages
    ADD CONSTRAINT messages_conversation_id_fkey FOREIGN KEY (conversation_id) REFERENCES chatbot.conversations(id) ON DELETE CASCADE;


--
-- TOC entry 5377 (class 2606 OID 33519)
-- Name: challenge_participants challenge_participants_challenge_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.challenge_participants
    ADD CONSTRAINT challenge_participants_challenge_id_fkey FOREIGN KEY (challenge_id) REFERENCES community.conservation_challenges(id) ON DELETE CASCADE;


--
-- TOC entry 5378 (class 2606 OID 33434)
-- Name: challenge_participants challenge_participants_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.challenge_participants
    ADD CONSTRAINT challenge_participants_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE CASCADE;


--
-- TOC entry 5359 (class 2606 OID 33384)
-- Name: comments comments_author_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.comments
    ADD CONSTRAINT comments_author_user_id_fkey FOREIGN KEY (author_user_id) REFERENCES auth.users(user_uuid) ON DELETE SET NULL;


--
-- TOC entry 5360 (class 2606 OID 25982)
-- Name: comments comments_moderated_by_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.comments
    ADD CONSTRAINT comments_moderated_by_fkey FOREIGN KEY (moderated_by) REFERENCES auth.users(id) ON DELETE SET NULL;


--
-- TOC entry 5361 (class 2606 OID 33504)
-- Name: comments comments_parent_comment_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.comments
    ADD CONSTRAINT comments_parent_comment_id_fkey FOREIGN KEY (parent_comment_id) REFERENCES community.comments(id) ON DELETE CASCADE;


--
-- TOC entry 5362 (class 2606 OID 33499)
-- Name: comments comments_post_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.comments
    ADD CONSTRAINT comments_post_id_fkey FOREIGN KEY (post_id) REFERENCES community.posts(id) ON DELETE CASCADE;


--
-- TOC entry 5376 (class 2606 OID 33429)
-- Name: conservation_challenges conservation_challenges_badge_code_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.conservation_challenges
    ADD CONSTRAINT conservation_challenges_badge_code_fkey FOREIGN KEY (badge_code) REFERENCES community.badges(code) ON DELETE SET NULL;


--
-- TOC entry 5384 (class 2606 OID 26014)
-- Name: content_reports content_reports_assigned_to_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.content_reports
    ADD CONSTRAINT content_reports_assigned_to_fkey FOREIGN KEY (assigned_to) REFERENCES auth.users(id) ON DELETE SET NULL;


--
-- TOC entry 5385 (class 2606 OID 26009)
-- Name: content_reports content_reports_reporter_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.content_reports
    ADD CONSTRAINT content_reports_reporter_user_id_fkey FOREIGN KEY (reporter_user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- TOC entry 5371 (class 2606 OID 33514)
-- Name: event_participants event_participants_event_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.event_participants
    ADD CONSTRAINT event_participants_event_id_fkey FOREIGN KEY (event_id) REFERENCES community.events(id) ON DELETE CASCADE;


--
-- TOC entry 5372 (class 2606 OID 33419)
-- Name: event_participants event_participants_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.event_participants
    ADD CONSTRAINT event_participants_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE CASCADE;


--
-- TOC entry 5370 (class 2606 OID 33414)
-- Name: events events_created_by_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.events
    ADD CONSTRAINT events_created_by_user_id_fkey FOREIGN KEY (created_by_user_id) REFERENCES auth.users(user_uuid) ON DELETE SET NULL;


--
-- TOC entry 5365 (class 2606 OID 33394)
-- Name: field_journals field_journals_owner_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.field_journals
    ADD CONSTRAINT field_journals_owner_user_id_fkey FOREIGN KEY (owner_user_id) REFERENCES auth.users(user_uuid) ON DELETE CASCADE;


--
-- TOC entry 5366 (class 2606 OID 33509)
-- Name: journal_entries journal_entries_journal_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.journal_entries
    ADD CONSTRAINT journal_entries_journal_id_fkey FOREIGN KEY (journal_id) REFERENCES community.field_journals(id) ON DELETE CASCADE;


--
-- TOC entry 5367 (class 2606 OID 33399)
-- Name: journal_entries journal_entries_observation_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.journal_entries
    ADD CONSTRAINT journal_entries_observation_id_fkey FOREIGN KEY (observation_id) REFERENCES biodiversity.observations(id) ON DELETE SET NULL;


--
-- TOC entry 5368 (class 2606 OID 33404)
-- Name: journal_entries journal_entries_scan_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.journal_entries
    ADD CONSTRAINT journal_entries_scan_id_fkey FOREIGN KEY (scan_id) REFERENCES ai_vision.scans(id) ON DELETE SET NULL;


--
-- TOC entry 5369 (class 2606 OID 33409)
-- Name: journal_entries journal_entries_species_key_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.journal_entries
    ADD CONSTRAINT journal_entries_species_key_fkey FOREIGN KEY (species_key) REFERENCES biodiversity.species(species_key) ON DELETE SET NULL;


--
-- TOC entry 5395 (class 2606 OID 33439)
-- Name: level_thresholds level_thresholds_badge_code_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.level_thresholds
    ADD CONSTRAINT level_thresholds_badge_code_fkey FOREIGN KEY (badge_code) REFERENCES community.badges(code) ON DELETE SET NULL;


--
-- TOC entry 5358 (class 2606 OID 33489)
-- Name: post_media post_media_post_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.post_media
    ADD CONSTRAINT post_media_post_id_fkey FOREIGN KEY (post_id) REFERENCES community.posts(id) ON DELETE CASCADE;


--
-- TOC entry 5363 (class 2606 OID 33494)
-- Name: post_reactions post_reactions_post_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.post_reactions
    ADD CONSTRAINT post_reactions_post_id_fkey FOREIGN KEY (post_id) REFERENCES community.posts(id) ON DELETE CASCADE;


--
-- TOC entry 5364 (class 2606 OID 33389)
-- Name: post_reactions post_reactions_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.post_reactions
    ADD CONSTRAINT post_reactions_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE CASCADE;


--
-- TOC entry 5356 (class 2606 OID 33379)
-- Name: posts posts_author_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.posts
    ADD CONSTRAINT posts_author_user_id_fkey FOREIGN KEY (author_user_id) REFERENCES auth.users(user_uuid) ON DELETE SET NULL;


--
-- TOC entry 5357 (class 2606 OID 25974)
-- Name: posts posts_moderated_by_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.posts
    ADD CONSTRAINT posts_moderated_by_fkey FOREIGN KEY (moderated_by) REFERENCES auth.users(id) ON DELETE SET NULL;


--
-- TOC entry 5392 (class 2606 OID 26128)
-- Name: support_ticket_messages support_ticket_messages_author_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.support_ticket_messages
    ADD CONSTRAINT support_ticket_messages_author_user_id_fkey FOREIGN KEY (author_user_id) REFERENCES auth.users(id) ON DELETE SET NULL;


--
-- TOC entry 5393 (class 2606 OID 26123)
-- Name: support_ticket_messages support_ticket_messages_ticket_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.support_ticket_messages
    ADD CONSTRAINT support_ticket_messages_ticket_id_fkey FOREIGN KEY (ticket_id) REFERENCES community.support_tickets(id) ON DELETE CASCADE;


--
-- TOC entry 5390 (class 2606 OID 26103)
-- Name: support_tickets support_tickets_assigned_to_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.support_tickets
    ADD CONSTRAINT support_tickets_assigned_to_fkey FOREIGN KEY (assigned_to) REFERENCES auth.users(id) ON DELETE SET NULL;


--
-- TOC entry 5391 (class 2606 OID 26098)
-- Name: support_tickets support_tickets_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.support_tickets
    ADD CONSTRAINT support_tickets_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- TOC entry 5373 (class 2606 OID 33524)
-- Name: user_badges user_badges_badge_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.user_badges
    ADD CONSTRAINT user_badges_badge_id_fkey FOREIGN KEY (badge_id) REFERENCES community.badges(id) ON DELETE CASCADE;


--
-- TOC entry 5374 (class 2606 OID 33424)
-- Name: user_badges user_badges_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.user_badges
    ADD CONSTRAINT user_badges_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE CASCADE;


--
-- TOC entry 5394 (class 2606 OID 33444)
-- Name: user_xp user_xp_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.user_xp
    ADD CONSTRAINT user_xp_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(user_uuid) ON DELETE CASCADE;


--
-- TOC entry 5375 (class 2606 OID 33449)
-- Name: xp_transactions xp_transactions_user_id_fkey; Type: FK CONSTRAINT; Schema: community; Owner: postgres
--

ALTER TABLE ONLY community.xp_transactions
    ADD CONSTRAINT xp_transactions_user_id_fkey FOREIGN KEY (user_id) REFERENCES community.user_xp(user_id) ON DELETE CASCADE DEFERRABLE INITIALLY DEFERRED;


--
-- TOC entry 5591 (class 0 OID 0)
-- Dependencies: 9
-- Name: SCHEMA ai_vision; Type: ACL; Schema: -; Owner: postgres
--

GRANT USAGE ON SCHEMA ai_vision TO wildnote_dev;


--
-- TOC entry 5592 (class 0 OID 0)
-- Dependencies: 7
-- Name: SCHEMA auth; Type: ACL; Schema: -; Owner: postgres
--

GRANT USAGE ON SCHEMA auth TO wildnote_dev;


--
-- TOC entry 5593 (class 0 OID 0)
-- Dependencies: 8
-- Name: SCHEMA biodiversity; Type: ACL; Schema: -; Owner: postgres
--

GRANT USAGE ON SCHEMA biodiversity TO wildnote_dev;


--
-- TOC entry 5594 (class 0 OID 0)
-- Dependencies: 11
-- Name: SCHEMA chatbot; Type: ACL; Schema: -; Owner: postgres
--

GRANT USAGE ON SCHEMA chatbot TO wildnote_dev;


--
-- TOC entry 5595 (class 0 OID 0)
-- Dependencies: 10
-- Name: SCHEMA community; Type: ACL; Schema: -; Owner: postgres
--

GRANT USAGE ON SCHEMA community TO wildnote_dev;


--
-- TOC entry 5597 (class 0 OID 0)
-- Dependencies: 240
-- Name: TABLE scan_feedback; Type: ACL; Schema: ai_vision; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE ai_vision.scan_feedback TO wildnote_dev;


--
-- TOC entry 5598 (class 0 OID 0)
-- Dependencies: 239
-- Name: TABLE scan_predictions; Type: ACL; Schema: ai_vision; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE ai_vision.scan_predictions TO wildnote_dev;


--
-- TOC entry 5599 (class 0 OID 0)
-- Dependencies: 238
-- Name: TABLE scans; Type: ACL; Schema: ai_vision; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE ai_vision.scans TO wildnote_dev;


--
-- TOC entry 5600 (class 0 OID 0)
-- Dependencies: 260
-- Name: TABLE admin_audit_log; Type: ACL; Schema: auth; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE auth.admin_audit_log TO wildnote_dev;


--
-- TOC entry 5601 (class 0 OID 0)
-- Dependencies: 237
-- Name: TABLE moderation_actions; Type: ACL; Schema: biodiversity; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE biodiversity.moderation_actions TO wildnote_dev;


--
-- TOC entry 5602 (class 0 OID 0)
-- Dependencies: 236
-- Name: TABLE observation_media; Type: ACL; Schema: biodiversity; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE biodiversity.observation_media TO wildnote_dev;


--
-- TOC entry 5603 (class 0 OID 0)
-- Dependencies: 235
-- Name: TABLE observations; Type: ACL; Schema: biodiversity; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE biodiversity.observations TO wildnote_dev;


--
-- TOC entry 5604 (class 0 OID 0)
-- Dependencies: 233
-- Name: TABLE species; Type: ACL; Schema: biodiversity; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE biodiversity.species TO wildnote_dev;


--
-- TOC entry 5605 (class 0 OID 0)
-- Dependencies: 234
-- Name: TABLE species_media; Type: ACL; Schema: biodiversity; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE biodiversity.species_media TO wildnote_dev;


--
-- TOC entry 5606 (class 0 OID 0)
-- Dependencies: 259
-- Name: TABLE species_proposals; Type: ACL; Schema: biodiversity; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE biodiversity.species_proposals TO wildnote_dev;


--
-- TOC entry 5607 (class 0 OID 0)
-- Dependencies: 254
-- Name: TABLE conversations; Type: ACL; Schema: chatbot; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE chatbot.conversations TO wildnote_dev;


--
-- TOC entry 5608 (class 0 OID 0)
-- Dependencies: 256
-- Name: TABLE message_feedback; Type: ACL; Schema: chatbot; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE chatbot.message_feedback TO wildnote_dev;


--
-- TOC entry 5609 (class 0 OID 0)
-- Dependencies: 255
-- Name: TABLE messages; Type: ACL; Schema: chatbot; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE chatbot.messages TO wildnote_dev;


--
-- TOC entry 5610 (class 0 OID 0)
-- Dependencies: 249
-- Name: TABLE badges; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.badges TO wildnote_dev;


--
-- TOC entry 5611 (class 0 OID 0)
-- Dependencies: 253
-- Name: TABLE challenge_participants; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.challenge_participants TO wildnote_dev;


--
-- TOC entry 5612 (class 0 OID 0)
-- Dependencies: 243
-- Name: TABLE comments; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.comments TO wildnote_dev;


--
-- TOC entry 5613 (class 0 OID 0)
-- Dependencies: 252
-- Name: TABLE conservation_challenges; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.conservation_challenges TO wildnote_dev;


--
-- TOC entry 5614 (class 0 OID 0)
-- Dependencies: 258
-- Name: TABLE content_reports; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.content_reports TO wildnote_dev;


--
-- TOC entry 5615 (class 0 OID 0)
-- Dependencies: 248
-- Name: TABLE event_participants; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.event_participants TO wildnote_dev;


--
-- TOC entry 5616 (class 0 OID 0)
-- Dependencies: 247
-- Name: TABLE events; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.events TO wildnote_dev;


--
-- TOC entry 5617 (class 0 OID 0)
-- Dependencies: 245
-- Name: TABLE field_journals; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.field_journals TO wildnote_dev;


--
-- TOC entry 5618 (class 0 OID 0)
-- Dependencies: 246
-- Name: TABLE journal_entries; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.journal_entries TO wildnote_dev;


--
-- TOC entry 5619 (class 0 OID 0)
-- Dependencies: 264
-- Name: TABLE level_thresholds; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.level_thresholds TO wildnote_dev;


--
-- TOC entry 5620 (class 0 OID 0)
-- Dependencies: 242
-- Name: TABLE post_media; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.post_media TO wildnote_dev;


--
-- TOC entry 5621 (class 0 OID 0)
-- Dependencies: 244
-- Name: TABLE post_reactions; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.post_reactions TO wildnote_dev;


--
-- TOC entry 5622 (class 0 OID 0)
-- Dependencies: 241
-- Name: TABLE posts; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.posts TO wildnote_dev;


--
-- TOC entry 5623 (class 0 OID 0)
-- Dependencies: 262
-- Name: TABLE support_ticket_messages; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.support_ticket_messages TO wildnote_dev;


--
-- TOC entry 5624 (class 0 OID 0)
-- Dependencies: 261
-- Name: TABLE support_tickets; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.support_tickets TO wildnote_dev;


--
-- TOC entry 5625 (class 0 OID 0)
-- Dependencies: 250
-- Name: TABLE user_badges; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.user_badges TO wildnote_dev;


--
-- TOC entry 5626 (class 0 OID 0)
-- Dependencies: 263
-- Name: TABLE user_xp; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.user_xp TO wildnote_dev;


--
-- TOC entry 5627 (class 0 OID 0)
-- Dependencies: 251
-- Name: TABLE xp_transactions; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.xp_transactions TO wildnote_dev;


--
-- TOC entry 5628 (class 0 OID 0)
-- Dependencies: 265
-- Name: TABLE v_leaderboard_top; Type: ACL; Schema: community; Owner: postgres
--

GRANT SELECT,INSERT,DELETE,UPDATE ON TABLE community.v_leaderboard_top TO wildnote_dev;


-- Completed on 2026-11-01 22:00:02

--
-- PostgreSQL database dump complete
--

\unrestrict GvJlMXX1FsNmkNng3AVWg5KSkH4ln9BWgIQDBF6juChVoiCjo1ToD649Zdet3Fr

