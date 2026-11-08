--
-- PostgreSQL database dump
--

\restrict A5y4klpRmGhihGxcZEifnAp2eVLwvtEkB04xr2ITSwRJRM5rgLjFpPcBybRbFLk

-- Dumped from database version 18.4
-- Dumped by pg_dump version 18.4

-- Started on 2026-11-09 00:25:44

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
-- TOC entry 5561 (class 0 OID 25422)
-- Dependencies: 240
-- Data for Name: scan_feedback; Type: TABLE DATA; Schema: ai_vision; Owner: postgres
--

COPY ai_vision.scan_feedback (id, scan_id, user_id, feedback_type, correct_species_key, comment, created_at) FROM stdin;
\.


--
-- TOC entry 5560 (class 0 OID 25405)
-- Dependencies: 239
-- Data for Name: scan_predictions; Type: TABLE DATA; Schema: ai_vision; Owner: postgres
--

COPY ai_vision.scan_predictions (id, scan_id, species_key, similarity_score, model_version, created_at) FROM stdin;
48cab435-5fd5-445a-9435-5e9a2511d33c	fd19a33c-7cad-4fbd-8ea5-e584fb48743f	pomelo_tree	0.4514629858999418	vit_b_16	2026-10-31 21:18:49.340975+07
e42b673a-9609-4deb-99d5-be60d3fbfe35	fd19a33c-7cad-4fbd-8ea5-e584fb48743f	sonneratia	0.440582827685494	vit_b_16	2026-10-31 21:18:49.340975+07
6b6f4fd8-b9e4-4c8a-ac36-f34ef292cb10	fd19a33c-7cad-4fbd-8ea5-e584fb48743f	coffee_tree	0.4385192249798571	vit_b_16	2026-10-31 21:18:49.340975+07
1d8d6785-6008-4673-895a-ed15105f5134	92617e11-db2c-4d3c-93e9-6eb4ef369bd6	cassava	0.3821439220681519	vit_b_16	2026-10-31 21:19:27.035093+07
7d0dddc1-1c7e-4c19-8f63-c73856a367e5	92617e11-db2c-4d3c-93e9-6eb4ef369bd6	green_algae	0.3661972585258593	vit_b_16	2026-10-31 21:19:27.035093+07
76b79fcd-6294-4671-b8ab-b06b375bf2a9	92617e11-db2c-4d3c-93e9-6eb4ef369bd6	black_pepper_plant	0.3383314109410753	vit_b_16	2026-10-31 21:19:27.035093+07
f8f10974-b5bf-4fb3-9e9c-26f546fbfa7c	760659bf-f02c-4945-9a17-e42c3bc40bd9	cassava	0.31394838422174076	vit_b_16	2026-10-31 21:19:47.926408+07
812f0753-6a54-495f-b507-c14bcb03fec0	760659bf-f02c-4945-9a17-e42c3bc40bd9	coffee_tree	0.3072841069710821	vit_b_16	2026-10-31 21:19:47.926408+07
f36948b5-f76b-4296-a169-5ad6d48e8641	760659bf-f02c-4945-9a17-e42c3bc40bd9	black_pepper_plant	0.3003232529091495	vit_b_16	2026-10-31 21:19:47.926408+07
89b47475-a704-4cdc-b520-4423b92e56fe	5a5d9be6-ef60-4c7d-99cc-f737fbef32d3	star_gooseberry	0.4239385134967717	vit_b_16	2026-10-31 21:20:16.753748+07
34abb12a-f838-498b-8050-d9b952d0a18e	5a5d9be6-ef60-4c7d-99cc-f737fbef32d3	black_pepper_plant	0.42181669340248884	vit_b_16	2026-10-31 21:20:16.753748+07
87ba430e-1c40-4137-9be6-29fcbc8e2ddf	5a5d9be6-ef60-4c7d-99cc-f737fbef32d3	hydrangea	0.38518267105934256	vit_b_16	2026-10-31 21:20:16.753748+07
0c86fcf0-565e-4303-aa69-ebf5489b8a8c	389742ea-fedb-44d0-bcb7-3f6338440ec7	beach_morning_glory	0.32474228675315325	vit_b_16	2026-10-31 21:20:55.229785+07
179f9f00-a2e1-4eab-95c3-901639817ace	389742ea-fedb-44d0-bcb7-3f6338440ec7	lily	0.3175074675615632	vit_b_16	2026-10-31 21:20:55.229785+07
5378361e-39ab-4ae6-96a1-652a4b73730e	389742ea-fedb-44d0-bcb7-3f6338440ec7	orchid	0.313854097742703	vit_b_16	2026-10-31 21:20:55.229785+07
08460ead-e80e-49e4-9bd8-dbc1216f2601	6188f2f2-2d51-4026-b0b0-a065db691458	forest_scorpion	0.8228175241945397	vit_b_16	2026-10-31 21:21:38.921921+07
d7782cd1-0055-4e3b-b510-d324b4862f90	6188f2f2-2d51-4026-b0b0-a065db691458	forest_scorpion	0.8070601985916693	vit_b_16	2026-10-31 21:21:38.921921+07
6c7e0afe-af2c-42b9-93bc-7360606ac1c5	6188f2f2-2d51-4026-b0b0-a065db691458	forest_scorpion	0.8038999274271701	vit_b_16	2026-10-31 21:21:38.921921+07
0335da64-a366-4136-8fdb-5faee8e53a6d	17ec3a56-1e03-4237-87b7-f34a02d20c33	perilla	0.5197682863176302	vit_b_16	2026-10-31 21:23:01.589673+07
457b6a00-d490-47e6-85f2-a6f38203473f	17ec3a56-1e03-4237-87b7-f34a02d20c33	bougainvillea	0.5049594570142768	vit_b_16	2026-10-31 21:23:01.589673+07
e48126c4-945b-4f84-b09a-d6490e8f1b47	17ec3a56-1e03-4237-87b7-f34a02d20c33	flamboyant_tree	0.48600797817047386	vit_b_16	2026-10-31 21:23:01.589673+07
46b773f3-720f-4b3f-8e39-57bc146989cf	c71068fb-91f8-4ed4-b02a-e1df4b2be146	grape	0.99	vit_b_16_hybrid_v2	2026-10-31 21:44:52.686879+07
c28f217c-46aa-473d-9787-1ab4c0673c79	c71068fb-91f8-4ed4-b02a-e1df4b2be146	coffee_tree	0.5498	vit_b_16_hybrid_v2	2026-10-31 21:44:52.686879+07
308ae0d3-f0ce-40d2-b4ab-2d1dcc8ea9f8	c71068fb-91f8-4ed4-b02a-e1df4b2be146	black_pepper_plant	0.5114	vit_b_16_hybrid_v2	2026-10-31 21:44:52.686879+07
fe1949bb-48fe-4746-8843-7f4fe1bc3215	6425e6d5-bc08-4f74-9f94-4e174a0e53c4	ri_chicken	0.99	vit_b_16_hybrid_v2	2026-10-31 23:16:14.566226+07
c87eac5f-8382-4db1-9f93-8ae61b5da618	6425e6d5-bc08-4f74-9f94-4e174a0e53c4	dong_tao_chicken	0.9363	vit_b_16_hybrid_v2	2026-10-31 23:16:14.566226+07
e3cb3444-1ab1-41f8-80f1-4eae46169a14	6425e6d5-bc08-4f74-9f94-4e174a0e53c4	pigeon	0.3944	vit_b_16_hybrid_v2	2026-10-31 23:16:14.566226+07
\.


--
-- TOC entry 5559 (class 0 OID 25390)
-- Dependencies: 238
-- Data for Name: scans; Type: TABLE DATA; Schema: ai_vision; Owner: postgres
--

COPY ai_vision.scans (id, user_id, image_object_key, status, model_version, selected_species_key, match_score, created_at, completed_at) FROM stdin;
fd19a33c-7cad-4fbd-8ea5-e584fb48743f	32da1658-df3e-482e-98d9-5f6cd79f8834	2d17de5440f242c48ee2cbd2260e8d19.jpg	no_match	vit_b_16	\N	0.4514629858999418	2026-10-31 21:18:49.340975+07	2026-10-31 21:18:49.340975+07
92617e11-db2c-4d3c-93e9-6eb4ef369bd6	32da1658-df3e-482e-98d9-5f6cd79f8834	fc728e4bea724e059cc02928b06b6390.jpg	no_match	vit_b_16	\N	0.3821439220681519	2026-10-31 21:19:27.035093+07	2026-10-31 21:19:27.035093+07
760659bf-f02c-4945-9a17-e42c3bc40bd9	32da1658-df3e-482e-98d9-5f6cd79f8834	faa5fec2e95b4633aeaabd3c6d0f395c.jpg	no_match	vit_b_16	\N	0.31394838422174076	2026-10-31 21:19:47.926408+07	2026-10-31 21:19:47.926408+07
5a5d9be6-ef60-4c7d-99cc-f737fbef32d3	32da1658-df3e-482e-98d9-5f6cd79f8834	5ea935c78b78487eb4addacdbc334966.jpg	no_match	vit_b_16	\N	0.4239385134967717	2026-10-31 21:20:16.753748+07	2026-10-31 21:20:16.753748+07
389742ea-fedb-44d0-bcb7-3f6338440ec7	32da1658-df3e-482e-98d9-5f6cd79f8834	37b47ec8ee484ae38aedfd171d255cc2.jpg	no_match	vit_b_16	\N	0.32474228675315325	2026-10-31 21:20:55.229785+07	2026-10-31 21:20:55.229785+07
6188f2f2-2d51-4026-b0b0-a065db691458	32da1658-df3e-482e-98d9-5f6cd79f8834	fc39d8654dc04372b78b8895079483d8.jpg	completed	vit_b_16	forest_scorpion	0.8228175241945397	2026-10-31 21:21:38.921921+07	2026-10-31 21:21:38.921921+07
17ec3a56-1e03-4237-87b7-f34a02d20c33	32da1658-df3e-482e-98d9-5f6cd79f8834	7b84937f2cfc4859ad9b611cf9d174a2.jpg	no_match	vit_b_16	\N	0.5197682863176302	2026-10-31 21:23:01.589673+07	2026-10-31 21:23:01.589673+07
c71068fb-91f8-4ed4-b02a-e1df4b2be146	32da1658-df3e-482e-98d9-5f6cd79f8834	9ca23ce95ffb4428af68b0d4c20c390e.jpg	completed	vit_b_16_hybrid_v2	grape	0.99	2026-10-31 21:44:52.686879+07	2026-10-31 21:44:52.686879+07
6425e6d5-bc08-4f74-9f94-4e174a0e53c4	c63766c2-5fc4-4d11-873d-7e9d4622fcd5	f69626364eac4da684cb71849e935ed6.jpg	completed	vit_b_16_hybrid_v2	ri_chicken	0.99	2026-10-31 23:16:14.566226+07	2026-10-31 23:16:14.566226+07
\.


--
-- TOC entry 5581 (class 0 OID 26050)
-- Dependencies: 260
-- Data for Name: admin_audit_log; Type: TABLE DATA; Schema: auth; Owner: postgres
--

COPY auth.admin_audit_log (id, actor_user_id, target_user_id, action_code, payload, created_at) FROM stdin;
e1a02843-1877-4957-9dd4-5aecf1680fa5	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	admin.account.created	{"roleCode": "community_manager"}	2026-10-28 08:12:55.181042+07
ca9d1962-d25f-46b4-8d2e-b88d6460951e	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	admin.account.created	{"roleCode": "science_moderator"}	2026-10-28 08:12:55.338543+07
eb2af010-54e8-42fa-941a-03f866955c61	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	admin.account.created	{"roleCode": "community_manager"}	2026-10-27 22:51:33.860897+07
5daaeda1-b6cd-4d90-b704-713c0bd8f996	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	admin.account.created	{"roleCode": "community_manager"}	2026-10-28 08:14:36.511251+07
7144572a-9ab3-4844-ab9a-0de02acde8d3	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	admin.account.created	{"roleCode": "science_moderator"}	2026-10-28 08:14:36.648192+07
da3862c9-e1af-44e8-a8a6-ffc32cdfcdee	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	user.role.assigned	{"roleCode": "customer"}	2026-10-28 08:05:30.314688+07
230bd9c9-b64b-4d25-92d0-821067ea8314	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	admin.account.created	{"roleCode": "science_moderator"}	2026-10-28 08:21:37.408354+07
2aabde19-3067-4400-8cbd-5890e17b7a7f	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	user.deleted	{"email": "final-check@example.com", "userId": "e87f7f49-5069-4bed-bd7c-28f6ef7a2742", "roleCodes": ["science_moderator"]}	2026-10-28 08:21:37.691487+07
ace136e9-3458-4ae1-9b04-d030493412f5	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	user.deleted	{"email": "phungntagcs230299@fpt.edu.vn", "userId": "318c3e77-1a83-44f6-9822-eebf4fbde360", "roleCodes": ["customer"]}	2026-10-31 21:08:53.514149+07
2493d86b-f993-4807-a552-50152e31f28b	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	user.deleted	{"email": "the_admin@wildnote.local", "userId": "deab5b96-df9b-4ba8-8629-c5058301e6bf", "roleCodes": ["customer", "super_admin"]}	2026-10-31 21:09:10.205256+07
0591f035-536a-412e-ab72-1094786a872d	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	user.deleted	{"email": "pjwypt@gmail.com", "userId": "adb9ad36-3058-4f15-a464-f17f74e17f69", "roleCodes": ["customer"]}	2026-10-31 21:09:14.723+07
c4379088-c016-468a-b003-ad9b068d20f3	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	user.deleted	{"email": "hohuynhuyennhi2006@gmail.com", "userId": "02d85eb9-e2e5-47f7-982d-aabd6eee7347", "roleCodes": ["customer"]}	2026-10-31 21:09:17.690191+07
0c6fea22-83d2-49fe-b9fe-6e58c7d9268d	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	user.deleted	{"email": "anhphung26122005@gmail.com", "userId": "59379ee9-ec1d-49ab-98e1-403269aca409", "roleCodes": ["customer"]}	2026-10-31 21:09:22.087926+07
ebd61936-7b50-452e-a8b8-1f970de38936	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	\N	user.deleted	{"email": "jy261205@gmail.com", "userId": "f0133715-1faa-4984-9c33-a4165b2abe56", "roleCodes": ["customer"]}	2026-10-31 21:09:25.235151+07
\.


--
-- TOC entry 5551 (class 0 OID 25234)
-- Dependencies: 230
-- Data for Name: oauth_accounts; Type: TABLE DATA; Schema: auth; Owner: wildnote_dev
--

COPY auth.oauth_accounts (id, user_id, provider, provider_subject, created_at) FROM stdin;
\.


--
-- TOC entry 5578 (class 0 OID 25761)
-- Dependencies: 257
-- Data for Name: otp_codes; Type: TABLE DATA; Schema: auth; Owner: wildnote_dev
--

COPY auth.otp_codes (email, purpose, code_hash, attempts, last_sent_at, expires_at, consumed_at, created_at) FROM stdin;
anhphung26122005@gmail.com	signup	4df131b98a048af699536f06c0161f983242207e1fa1cc165a8c80a63aa17eba	0	2026-10-31 21:11:52.433081+07	2026-10-31 21:16:52.433081+07	2026-10-31 21:12:12.722497+07	2026-10-31 21:11:52.460143+07
pjwypt@gmail.com	signup	3abc40ebee973d9703842b28f97fa3d8394471a80ffb0a1cb525c2e5da15b294	0	2026-10-31 23:14:59.05064+07	2026-10-31 23:19:59.05064+07	2026-10-31 23:15:20.058704+07	2026-10-31 23:14:59.054233+07
\.


--
-- TOC entry 5553 (class 0 OID 25272)
-- Dependencies: 232
-- Data for Name: password_reset_tokens; Type: TABLE DATA; Schema: auth; Owner: wildnote_dev
--

COPY auth.password_reset_tokens (id, user_id, token_hash, expires_at, used_at, created_at) FROM stdin;
\.


--
-- TOC entry 5548 (class 0 OID 25175)
-- Dependencies: 227
-- Data for Name: permissions; Type: TABLE DATA; Schema: auth; Owner: wildnote_dev
--

COPY auth.permissions (id, code, service_name, description, created_at) FROM stdin;
e2797fb7-6bc3-413d-982f-3e45d17e2712	auth.users.view	auth	View user accounts	2026-10-27 01:33:01.768+07
c951ea72-1d65-4a67-b30d-0011670e8a14	auth.users.manage	auth	Manage account status and users	2026-10-27 01:33:01.768+07
f19d4e76-5f5d-4f43-ac57-6ea0e0cecf72	auth.roles.assign	auth	Grant/revoke authorized administrative roles	2026-10-27 01:33:01.768+07
abba17cc-9b00-4b33-a7fe-5c1e3350d068	biodiversity.species.create	biodiversity	Create species records	2026-10-27 01:33:01.768+07
995cbc09-304a-408a-9a8d-51b4fd61dd1a	biodiversity.species.update	biodiversity	Update species records	2026-10-27 01:33:01.768+07
c585ac00-224f-4e1a-9455-02518635f5ba	biodiversity.species.approve	biodiversity	Approve species change requests, if this workflow is implemented	2026-10-27 01:33:01.768+07
edcaf302-8092-4703-b165-5c47f13df8a5	biodiversity.media.manage	biodiversity	Manage species images and attribution	2026-10-27 01:33:01.768+07
4f288064-bfb5-4742-aaf7-27cef91b14c2	biodiversity.observations.review	biodiversity	Moderate research observations	2026-10-27 01:33:01.768+07
828b488b-ca4c-4ef9-90e1-406afe12645d	community.posts.moderate	community	Hide, restore or moderate posts	2026-10-27 01:33:01.768+07
b3343b2f-1aef-4043-bc48-40896906bbf5	community.comments.moderate	community	Hide, restore or moderate comments	2026-10-27 01:33:01.768+07
a40eb9ce-ada5-44c9-82fe-5caf26861710	community.events.manage	community	Create or manage community events	2026-10-27 01:33:01.768+07
605bd9de-1e3c-4b17-b855-c0c4dfb7079f	community.challenges.manage	community	Manage conservation challenges	2026-10-27 01:33:01.768+07
441f437a-6582-4e32-b282-e7432daff2b2	ai.feedback.review	ai_vision	Review citizen feedback on AI scans	2026-10-30 12:03:02.883388+07
1ba54a34-ecef-44ba-a9b2-764e22c11f9f	ai.quota.view	ai_vision	View AI service health and quota information	2026-10-30 12:03:02.883388+07
\.


--
-- TOC entry 5552 (class 0 OID 25251)
-- Dependencies: 231
-- Data for Name: refresh_tokens; Type: TABLE DATA; Schema: auth; Owner: wildnote_dev
--

COPY auth.refresh_tokens (id, user_id, token_hash, expires_at, revoked_at, created_at, replaced_by) FROM stdin;
b6474899-be61-40f3-8036-4ad324f9a2f1	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	7525f90670cb553bab811adece19c554cc4982b7169778d7d9544dd83a8f8d9a	2026-11-10 17:39:12.382487+07	\N	2026-10-27 17:39:12.38947+07	\N
5e823171-adcc-46e0-9812-77a4ee34fb54	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	f0c513d37c1f36c221bc331c2cc29cea851f9ad3f643ac9bd1137ae42737fb71	2026-11-10 21:28:25.335358+07	\N	2026-10-27 21:28:25.352777+07	\N
4faba4ac-63db-4c7b-b6e1-b4ad32d281e6	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	7e91d0ecde6e9be16c69264975caf3f2462ec0e22e47244fe33e0d35e49dbeef	2026-11-10 21:32:41.396394+07	\N	2026-10-27 21:32:41.396989+07	\N
0a47c22a-ec05-47e6-9c3a-683bd61b2f2b	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	af7fd637a9667244f49181bc12f56d23c92ca524bb317ba0267dc18ed02399ae	2026-11-10 22:04:55.539738+07	\N	2026-10-27 22:04:55.545583+07	\N
df9bd12b-26e5-45d3-9f49-742b2b4ee2ad	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	2f7fd148a19cc7982472f611e76fef467069105bc3cbb0eda954850bf40bde32	2026-11-10 22:05:50.191189+07	\N	2026-10-27 22:05:50.191799+07	\N
e11d4241-0fed-4257-bf9f-6001da4be58f	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	cae834968ce93ba58dbc6ef7d4184e67d3529339bf385b0896976dd7674a0c50	2026-11-10 22:06:28.927054+07	\N	2026-10-27 22:06:28.927537+07	\N
3621ddfc-248f-4c82-9cd1-5b625dc47f6e	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	259dae301888f6e93f9e12f2786fb899f54564e2bcafdb77e18398a0ee87691e	2026-11-10 22:06:52.193564+07	\N	2026-10-27 22:06:52.194035+07	\N
5bb21ebf-f86e-4caf-8b2b-a5f36affb82a	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	ecf1b949a0877720969a0fdea08d618a301f837464173e50c4f737e4defd06da	2026-11-10 22:07:43.290662+07	\N	2026-10-27 22:07:43.291265+07	\N
fa295298-8438-4007-966d-3972bef576c5	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	c624d6017c53ba202f8e4e19e848b07b2015e86e88dae5b3357de5ce69a63583	2026-11-10 22:21:47.262415+07	\N	2026-10-27 22:21:47.265852+07	\N
f07bbcf0-29f9-479b-9643-42013f4801d3	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	dbe72518eeb8c14c40594cb3820a1081a23b8d684f1709978e1b7dbea75e92cb	2026-11-10 22:23:55.082267+07	\N	2026-10-27 22:23:55.082755+07	\N
926ceab8-75dc-4a05-846a-cf8814c1ecb2	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	bf3ae307786785012f4b7a765a029c2ad2d900c7df78b175f4b91ad39032844b	2026-11-10 22:32:02.235432+07	\N	2026-10-27 22:32:02.236216+07	\N
7b603477-2983-43d2-be37-856bf68de016	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	5555aa7fa697d1092573cd1e9c245d5062b8e185850a0eb8246c3895947dc535	2026-11-10 22:39:04.820632+07	\N	2026-10-27 22:39:04.821261+07	\N
bb38a98a-0561-4e37-b63a-ee947a0ca866	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	bdf4f250316afcb1a231e65d22af9600ef746568837d89e1e73e2267d04ef2be	2026-11-10 22:45:20.62852+07	\N	2026-10-27 22:45:20.629084+07	\N
de176efa-01dd-485d-a34c-1f2f65f18218	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	12bee56132e8d56b6cdc98d10376979fe9025e42ccf4ae2a5853c0adb2a6c0ca	2026-11-10 22:46:38.892131+07	\N	2026-10-27 22:46:38.892678+07	\N
9ddb84fe-8c98-4cf9-bcc1-ce83af8025fa	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	f3209b2549c2378583982a4906b2f747317266e799df6e1ce6ecd5270d1b5b24	2026-11-10 22:47:18.347312+07	\N	2026-10-27 22:47:18.347746+07	\N
7dd17331-5e2e-4b14-b5e0-c3f94f7e88a7	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	9c567ed24abdde449905c7679218102fea7ba426f451401cc3f4bfc0e25924c7	2026-11-11 08:02:08.222007+07	\N	2026-10-28 08:02:08.234501+07	\N
1601bc27-88cd-41f7-a58e-60538820412e	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	ce4c53b2a6c7f32f60e342bddaaef982ea24e49fcbb452bfc96cd69e42c2774d	2026-11-11 08:02:39.408459+07	\N	2026-10-28 08:02:39.409557+07	\N
eab9762a-f0ad-44cf-8840-7074e0f6bf9c	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	0cf53ad9d8429710b4646914927170716694a934c70badd22ce32d737361f117	2026-11-11 08:12:55.059896+07	\N	2026-10-28 08:12:55.064862+07	\N
15a60e79-e45a-4de1-9a61-eefd37521fe7	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	2bd44a62c28314ec9c4af5b03d86b19f5bd471f11cceb552c18d3c62edb080e4	2026-11-11 08:14:36.484319+07	\N	2026-10-28 08:14:36.488621+07	\N
fddd5965-ba77-4cd3-8699-49bf1095f274	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	b0249bdf41b8b436a57068a8521c33fee35f29786ba9ca5e5edf7a854f543fd3	2026-11-11 08:16:55.894864+07	\N	2026-10-28 08:16:55.895958+07	\N
b060a9aa-2b35-4773-b807-c4cefb2341c0	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	8e2951ca41865f65ef205b992a50cef7feed1f9d34f28f32cc7f210afe6c567c	2026-11-11 08:21:37.360187+07	\N	2026-10-28 08:21:37.374288+07	\N
d01d81d9-fe8e-4c65-8b53-b14c78769d96	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	89cd6c2d25a9a4c28049860312bb5adf123dfd64688b1f44faf1e5a098947528	2026-11-12 22:42:49.663217+07	\N	2026-10-29 22:42:49.675114+07	\N
7edcbf25-a611-40f9-85c6-1e2cd9bf3ff3	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	23d4051fbdd982a8583f4d65bbf6bb6e6aa16b19d17d2b37c1738259a1c33f23	2026-11-12 23:16:48.826765+07	\N	2026-10-29 23:16:48.827395+07	\N
80236f9b-9e85-48ca-930d-a6ada7d68075	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	d6b1af6ebef95c98dd78ee562d389054da3a84eb32a702aa13bd0779c997ba7c	2026-11-13 08:52:06.857313+07	\N	2026-10-30 08:52:06.906771+07	\N
82063312-88db-4f96-aeb3-98b958d1584c	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	664c56dcc53f9b63a8ade7dd296d6314577725abfecc4b19ce8375eff3d580a7	2026-11-13 11:28:23.376709+07	\N	2026-10-30 11:28:23.396155+07	\N
cfa434e4-eee9-4d3e-8e06-9c6c1a297072	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	a626df55c43b8ea15ad3e830f2bf6d56862075694f26614442f9c20bf07037e0	2026-11-13 11:29:16.834869+07	\N	2026-10-30 11:29:16.844216+07	\N
ad990834-920f-4c8f-99dd-26aa310820c4	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	33bf0fe9f250b0ae252563a0ad8cfbd0f66a401482ef5fe9a50a952b72cec7da	2026-11-13 11:33:48.411824+07	\N	2026-10-30 11:33:48.412239+07	\N
0705cdcc-3bb7-4ebb-a738-935c36e03c9a	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	79bbea9cbbee5f459665b2a2abff408a50a446c96f9174d7e2a8c4ecf7585ded	2026-11-13 11:38:04.428335+07	\N	2026-10-30 11:38:04.42891+07	\N
89104c58-a5f7-4897-98d9-fbf5e6e2bc42	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	1c0d8b06f8ac866d6a253dd7745b7ce0ece9583dc89e3e6429537ea1a78e973b	2026-11-13 11:38:32.641733+07	\N	2026-10-30 11:38:32.642249+07	\N
a3e1e363-b10a-4a68-8fc7-e2dfb8518645	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	31e6dcda7caa5563e73b3e906bb289d72b5074a7ff5bfeb9ea623f7de5b8cdb7	2026-11-13 11:38:39.257695+07	\N	2026-10-30 11:38:39.259025+07	\N
c9198453-570a-4c28-9761-87fc4c95f900	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	47e156b9d0f6c2fe8f6811a418bcb32fd237ccbd3defc3bc83dcf601f300b16a	2026-11-13 11:39:37.073988+07	\N	2026-10-30 11:39:37.074753+07	\N
366efec6-03bc-4fb0-8cbf-7a9cc2ad46d3	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	5a7c12a6a1d8f2351097bab60f8f6ff73d0211383fa43962d08b745a49feb259	2026-11-13 12:04:21.537407+07	\N	2026-10-30 12:04:21.550153+07	\N
7d1a9709-27ef-41f2-ac00-7f6418261047	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	a6d788c9a1d1375024a5d0156da6c77ae33f7e79aa12dc4eb2c9de75a60a59ed	2026-11-13 12:04:38.33675+07	\N	2026-10-30 12:04:38.337393+07	\N
6cbb2009-3eca-4b49-a299-63d4b388ae5e	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	11984b4291b1e62c713c3c212d4c2bf43e1049e2026de25f867c8901e1b59475	2026-11-13 12:12:17.907904+07	\N	2026-10-30 12:12:17.910032+07	\N
cc6c8ba9-bf35-4ea1-851f-cc398cc3010b	32da1658-df3e-482e-98d9-5f6cd79f8834	4f826dfd471a867f837ce95a6c114e5da789842e9cce56a4b92cecfcddbc7c9d	2026-11-14 21:12:12.726574+07	2026-10-31 21:44:18.576437+07	2026-10-31 21:12:12.732397+07	f2e203b7-84ff-4022-9546-78cc582469d5
db98a45b-2787-42c6-9bc9-39b0c881879a	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	ca6e21aa27a26b16b156f7e970c16a0442863188133008ed7d19138aaa2c064a	2026-11-13 12:13:19.560907+07	\N	2026-10-30 12:13:19.561357+07	\N
15643260-b10d-4d07-ab53-0817e3a510ed	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	83040d58b914e6f1fd5ee4c18e502d13e818cd7048e5040140e9a34da02d31c5	2026-11-13 12:13:28.032427+07	\N	2026-10-30 12:13:28.032966+07	\N
e25e8459-9bd2-4bf2-ad3d-46f97b96aeb5	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	9151bbf049c7c4fdeec10d4f8135f26b5c4fd1e4c99c6213ed8c6e3eec144a31	2026-11-13 12:15:20.824805+07	\N	2026-10-30 12:15:20.825875+07	\N
eadde76e-923d-4e81-b0c7-58031cdcf815	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	41830b23b7088c8010c5a88d471f9609104eed134d4af6cf8c22af49da28291b	2026-11-13 12:15:28.512197+07	\N	2026-10-30 12:15:28.513473+07	\N
f2e203b7-84ff-4022-9546-78cc582469d5	32da1658-df3e-482e-98d9-5f6cd79f8834	4d5b1c52183d2dba00c91941ab899453e16761a56886a25679555205cecf12b5	2026-11-14 21:44:18.5648+07	2026-10-31 21:46:43.961796+07	2026-10-31 21:44:18.567195+07	45673dec-e32e-42b7-9984-e889d7fb25c9
72eb9bf2-71b5-4812-a3e3-1e353bc62653	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	b26b4e728452aa5d273cb26e82630491ce0cdd4f0194095d16a9ecb5456ad426	2026-11-13 12:15:43.928652+07	\N	2026-10-30 12:15:43.929231+07	\N
5d6826fb-0e58-42bd-9dc3-fbf5ba5abb1e	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	7d0c14ce60a843cfa53ce24bd2a01f2a02995d37ad5e9057d40643003c0f9ad5	2026-11-13 12:16:12.591189+07	\N	2026-10-30 12:16:12.593828+07	\N
45673dec-e32e-42b7-9984-e889d7fb25c9	32da1658-df3e-482e-98d9-5f6cd79f8834	8bc3a24b2ed3d33d9541ac34b9dd0a022c4430759e0ca1ab6e238d2d6c7b501c	2026-11-14 21:46:43.960932+07	2026-10-31 21:58:48.87918+07	2026-10-31 21:46:43.961193+07	90270ca2-1e68-4aa8-b624-024bfffa80c4
68cec7bb-e33e-459b-80fe-372a8efd048c	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	4851ebca21fa4474e3a2eaaf0977af49a966b0a8f2f4cc75aaf3f6f75333f488	2026-11-13 12:16:13.027692+07	\N	2026-10-30 12:16:13.028164+07	\N
40ddc44d-0f26-4ed3-a48b-a15c1b700dc6	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	51d88c2e9939eb0dcbd7fc04ee927edb0faaa22aeff4f6663d5f794db9329299	2026-11-13 12:16:25.824976+07	\N	2026-10-30 12:16:25.826044+07	\N
90270ca2-1e68-4aa8-b624-024bfffa80c4	32da1658-df3e-482e-98d9-5f6cd79f8834	9e13e1a0ffa6d0d4e4c8ab56baf78090eb94a747ab42ab3f2ef46e4a9ddc2bbf	2026-11-14 21:58:48.877391+07	2026-10-31 22:12:16.838946+07	2026-10-31 21:58:48.878319+07	7adffc98-691c-4160-afa0-9e1dd6567c1f
da426f3d-954a-48e1-9d08-8b24944fefa6	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	6a54b009979141973fe17b00d70ccae119770776c14da07b479425027506b76b	2026-11-13 12:17:33.583073+07	\N	2026-10-30 12:17:33.583917+07	\N
ce7c598a-19f1-4ebc-8096-cc772a934192	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	3961e2fb4ba8c569e96e4a16c655403af6fcf0d2aa7d721fba0950c237ad3ff4	2026-11-13 12:17:47.06109+07	\N	2026-10-30 12:17:47.061694+07	\N
897621b8-1f2e-456a-8f6d-1b431fafe9a1	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	5c2032656502ba01ca233fdd49fdd9189aa8f72b33257438b5cb26cf808f4272	2026-11-13 12:17:56.581281+07	\N	2026-10-30 12:17:56.581893+07	\N
2fd951ae-f26b-4bd1-a237-e9b061e29bf7	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	391adf8edbdec98c6bed6fbf6e2b0a0115d9c3657cb6dcd91312bdbf6deae385	2026-11-13 12:21:39.832605+07	\N	2026-10-30 12:21:39.83384+07	\N
7adffc98-691c-4160-afa0-9e1dd6567c1f	32da1658-df3e-482e-98d9-5f6cd79f8834	3c94e83603ca785eb9f11546122202822278f1f2668c739da7eb4310396c8652	2026-11-14 22:12:16.838177+07	2026-10-31 22:13:38.639612+07	2026-10-31 22:12:16.838417+07	532bfcfe-7c5d-47b5-93a0-8e9942068f3b
1dce4d0f-fd50-4c4f-85d1-4b67cafebf00	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	9eeebdbf799bcce41412cff14040276c0d651fcce95d4ac44db6f6c29728dc9a	2026-11-13 12:21:40.213551+07	\N	2026-10-30 12:21:40.217648+07	\N
cbeb7af4-9861-4674-b3aa-69a9b6b3f336	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	a8f1378fbbcfdd95740f0423be3065e71b986f64d71a67f5efc09dbf07ac8e85	2026-11-14 17:21:40.176806+07	\N	2026-10-31 17:21:40.281758+07	\N
52bcca80-90c8-424a-90f7-a885af287693	32da1658-df3e-482e-98d9-5f6cd79f8834	e5fcbe7c2e7f6d94bead4c9d811410322669a0c3326b6896b9e88ecc53c1d7f3	2026-11-14 22:15:01.677921+07	\N	2026-10-31 22:15:01.678102+07	\N
bb7efd62-034b-437b-ad03-f34c970b7dd0	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	3a8813f22b1203fdd2b52891a3759563b5fb92f031c0b80ce5da830ae6009a82	2026-11-14 17:53:03.704848+07	\N	2026-10-31 17:53:03.705803+07	\N
532bfcfe-7c5d-47b5-93a0-8e9942068f3b	32da1658-df3e-482e-98d9-5f6cd79f8834	66c8f6ec116917aed58f5e61d373a4e9123bc0e8e0bf403ca044212938b7ef83	2026-11-14 22:13:38.638834+07	2026-10-31 22:15:01.678565+07	2026-10-31 22:13:38.639033+07	52bcca80-90c8-424a-90f7-a885af287693
be6aa158-aac2-472e-982f-1c72e4243640	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	385bf5167a5b4eb66099ffbae73f236959b401e20fa94c84def6f9aae3e456c7	2026-11-14 23:06:10.696722+07	\N	2026-10-31 23:06:10.698338+07	\N
bfdad6f4-f565-4082-8649-fbc99c726e55	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	44bcae579fec5124d2a3962386ccee7e37277148cdbd1ebded8c8cc1e66901a0	2026-11-14 17:56:35.551518+07	\N	2026-10-31 17:56:35.552601+07	\N
2be621fb-f105-4bd9-a2f5-30d18ddd6a1b	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	f02dd6cd705bf72d6a3e669b7062616f6426a3ab2767635070d4f6e789dd4b2c	2026-11-14 21:07:49.244697+07	\N	2026-10-31 21:07:49.246205+07	\N
3ccf4835-fb3d-47bd-9477-1caff4c668a6	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	ffc21f1f57f3b6695ebc244ca9be8af6cb7b0c71b0e2aa8aa1c67bc8def627a9	2026-11-14 21:08:35.912328+07	\N	2026-10-31 21:08:35.912766+07	\N
f689b34d-0ae3-4c67-96f1-c9ccdc78481c	c63766c2-5fc4-4d11-873d-7e9d4622fcd5	e54eb8806eea5e7e8f9883a02bd1d43d2b0f33efe6574e757bf060e488ffda00	2026-11-14 23:25:04.047146+07	\N	2026-10-31 23:25:04.047762+07	\N
4738204f-3b77-4141-93ae-0270f2bea67b	c63766c2-5fc4-4d11-873d-7e9d4622fcd5	89f66db8514b659393ea01becbba55ca5b6d7ae47c8408a39c0c4096e46e209b	2026-11-14 23:15:20.062178+07	2026-10-31 23:25:04.048787+07	2026-10-31 23:15:20.06501+07	f689b34d-0ae3-4c67-96f1-c9ccdc78481c
\.


--
-- TOC entry 5550 (class 0 OID 25214)
-- Dependencies: 229
-- Data for Name: role_permissions; Type: TABLE DATA; Schema: auth; Owner: wildnote_dev
--

COPY auth.role_permissions (role_id, permission_id) FROM stdin;
84984d88-a712-4f5b-9158-2d8da4794091	abba17cc-9b00-4b33-a7fe-5c1e3350d068
84984d88-a712-4f5b-9158-2d8da4794091	995cbc09-304a-408a-9a8d-51b4fd61dd1a
84984d88-a712-4f5b-9158-2d8da4794091	c585ac00-224f-4e1a-9455-02518635f5ba
84984d88-a712-4f5b-9158-2d8da4794091	edcaf302-8092-4703-b165-5c47f13df8a5
84984d88-a712-4f5b-9158-2d8da4794091	4f288064-bfb5-4742-aaf7-27cef91b14c2
7d74a91c-50b5-4843-a249-e6c5a7ae6423	828b488b-ca4c-4ef9-90e1-406afe12645d
7d74a91c-50b5-4843-a249-e6c5a7ae6423	b3343b2f-1aef-4043-bc48-40896906bbf5
7d74a91c-50b5-4843-a249-e6c5a7ae6423	a40eb9ce-ada5-44c9-82fe-5caf26861710
7d74a91c-50b5-4843-a249-e6c5a7ae6423	605bd9de-1e3c-4b17-b855-c0c4dfb7079f
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	e2797fb7-6bc3-413d-982f-3e45d17e2712
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	c951ea72-1d65-4a67-b30d-0011670e8a14
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	f19d4e76-5f5d-4f43-ac57-6ea0e0cecf72
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	abba17cc-9b00-4b33-a7fe-5c1e3350d068
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	995cbc09-304a-408a-9a8d-51b4fd61dd1a
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	c585ac00-224f-4e1a-9455-02518635f5ba
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	edcaf302-8092-4703-b165-5c47f13df8a5
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	4f288064-bfb5-4742-aaf7-27cef91b14c2
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	828b488b-ca4c-4ef9-90e1-406afe12645d
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	b3343b2f-1aef-4043-bc48-40896906bbf5
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	a40eb9ce-ada5-44c9-82fe-5caf26861710
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	605bd9de-1e3c-4b17-b855-c0c4dfb7079f
84984d88-a712-4f5b-9158-2d8da4794091	441f437a-6582-4e32-b282-e7432daff2b2
84984d88-a712-4f5b-9158-2d8da4794091	1ba54a34-ecef-44ba-a9b2-764e22c11f9f
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	441f437a-6582-4e32-b282-e7432daff2b2
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	1ba54a34-ecef-44ba-a9b2-764e22c11f9f
\.


--
-- TOC entry 5547 (class 0 OID 25158)
-- Dependencies: 226
-- Data for Name: roles; Type: TABLE DATA; Schema: auth; Owner: wildnote_dev
--

COPY auth.roles (id, code, name, description, is_system, created_at) FROM stdin;
2eb5a400-85a0-4597-bca1-3f80fbd3dd37	customer	Customer	Standard registered user	t	2026-10-27 01:33:01.768+07
84984d88-a712-4f5b-9158-2d8da4794091	science_moderator	Science Moderator	Review scientific content, species and observations	t	2026-10-27 01:33:01.768+07
7d74a91c-50b5-4843-a249-e6c5a7ae6423	community_manager	Community Manager	Moderate social content and manage community activities	t	2026-10-27 01:33:01.768+07
2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	super_admin	Super Admin	Manage users, permissions and all administrative areas	t	2026-10-27 01:33:01.768+07
\.


--
-- TOC entry 5549 (class 0 OID 25190)
-- Dependencies: 228
-- Data for Name: user_roles; Type: TABLE DATA; Schema: auth; Owner: wildnote_dev
--

COPY auth.user_roles (user_id, role_id, assigned_by, assigned_at) FROM stdin;
eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	2f1b4c91-f2c4-47b3-b741-9bb7e1d14ca6	\N	2026-10-27 17:38:49.380666+07
32da1658-df3e-482e-98d9-5f6cd79f8834	2eb5a400-85a0-4597-bca1-3f80fbd3dd37	\N	2026-10-31 21:11:52.457704+07
c63766c2-5fc4-4d11-873d-7e9d4622fcd5	2eb5a400-85a0-4597-bca1-3f80fbd3dd37	\N	2026-10-31 23:14:59.053292+07
\.


--
-- TOC entry 5546 (class 0 OID 25137)
-- Dependencies: 225
-- Data for Name: users; Type: TABLE DATA; Schema: auth; Owner: wildnote_dev
--

COPY auth.users (id, email, password_hash, display_name, avatar_url, is_active, is_verified, created_at, updated_at, user_uuid) FROM stdin;
eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	admin@wildnote.local	$argon2id$v=19$m=65536,t=3,p=4$kZB3qiOUjeZ0hziMD6g90Q$o41m3DAWQPGjDqv+GQjf+pKAiYhLgmKvLABdX6BnL+4	Wildnote Super Admin	\N	t	t	2026-10-27 17:38:49.378922+07	2026-10-30 11:28:10.173173+07	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0
32da1658-df3e-482e-98d9-5f6cd79f8834	anhphung26122005@gmail.com	$argon2id$v=19$m=65536,t=3,p=4$NQE5W0F0UneyXIFYMIjAuw$8pUTsNuiGbSQ7uVwb0aNfrjEmx/FizB2J7qTV5u9EdM	N P	https://dad-attorneys-documentary-integrated.trycloudflare.com/auth/avatars/c1b746998b964107aad6cdf0c21c2bf9.jpg	t	t	2026-10-31 21:11:52.372055+07	2026-10-31 21:58:57.248279+07	32da1658-df3e-482e-98d9-5f6cd79f8834
c63766c2-5fc4-4d11-873d-7e9d4622fcd5	pjwypt@gmail.com	$argon2id$v=19$m=65536,t=3,p=4$1w4FiUoBI4E0dGlTLlsChg$ZlN7BLTsyZuBxlQPJP1CQ7qoopIgEyMOld8kKnUv3AM	Aph	data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAAUDBAQEAwUEBAQFBQUGBwwIBwcHBw8LCwkMEQ8SEhEPERETFhwXExQaFRERGCEYGh0dHx8fExciJCIeJBweHx7/2wBDAQUFBQcGBw4ICA4eFBEUHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh4eHh7/wAARCAEAAJ0DASIAAhEBAxEB/8QAHQAAAgEFAQEAAAAAAAAAAAAAAwQCAQUGBwgACf/EAD0QAAIBAwIEBAQEBAQGAwEAAAECAwAEEQUhBhIxQQcTUWEIInGBFDKRoSNCYrEVFqLBJFJygpLRs+Hi8P/EABQBAQAAAAAAAAAAAAAAAAAAAAD/xAAUEQEAAAAAAAAAAAAAAAAAAAAA/9oADAMBAAIRAxEAPwDZ7rQmQHtTRWqFaBRogaGYsU4VqhSgT8uqiOmvLqvl0CojqYTHaj8gqSx0AAhqQSjiOpiP2oFwlV5DTISq+XQJOu1BkXan3j9qC8dBbZUOCKWZCKuckftS0kdBb3X2pWeMYNXKSOlJ0NBaJowc5q3TJh9hV5nj2zVumQ82xxQbOIwPWo8me1MctV5fagW5Paq+XtTISq8goFvLrwjpoJ7VXk9qBURVNYqYEdTWPagWEYqXl0zyYqoSgVEftUxH7Uxy4qqrntQJvHQXiFXF46C8fXagtksP6elAkhq6vHQHi9qC0yRUlcRVfJYvakp4fagsM0fXakpohzdKvdxDjfFW6aP56DYISpBKKFqoWgFy0nrOpaZotg9/q+oWthaJs01xKEUH0yep9hVwlaKCF5pnVIo1LuzHAVQMkmuNPGbiU8a8TQXuqXFwthJIYtIsYTg+VnHnN6c3X6YoOhrnxm8OltZZLHX01K4Q8qWttDJ5jt2xlQAP6jtWnOLfG7jq+1gwaPqOi8Pxhv4VqEFxOw/rZhjJ9ABWoLv8XpOrrpmjXZiW+UFmk+ZlO42br0qN3wlKZY5bW+LyFgZDLsc5/MDQdS+B/i1qPEuuHhPi20toNWaJpbO7tgViu1Xdl5T+VwN9tjg7DvugJXDcettw3x3wnrdw8KQWeopK8sbkuIgyiTK+nKT/AGrue2kgureO6tZUmt5kEkUiHKuhGVYHuCMUEQlSC0XkqQSgDyZ6ipCP2o4SpBaBUx0No/anCtQZKBB4qC0VXF0oLpQW2SOlZ4tjV1kSlJk60FkuY+uatk0R56v9zETmrbNH89BmoWq8tTC1ILQYV4ya/Y8OcAX1xfyKgu+WyjBGeZpdsY9OXmJ9hXHHFdzpseu/4rPcc8scYjiiTGIwOmB2rfXxc6w9rJpNjL5osobd7mVYhl5ZHbkVR6DCsT9QK5f4jsYGH4uALbAkB1Ow36bDvQW/VL6K7uZZwryTMRyuTgIPQAVfeDtWnnmFlLKDyqW5pHLM/sPSsajzaxtMmWZhyq4xhfX70W3aJi135TRtEQW8qTBz6gY2oM1vdBS8v1nmvFhtMHz5ZCTIBjoCxxj9K6O+FDiG5gt9Q8PNUuvxDadGLzSpi2fMtGOGUf8ASxH/AJH0rnTSJY9f0F4p8xiUNGxzkjB2P16GrvwJxnacHeKXCU0NzK1rpTGyv5GXlDRSHlce4AOftQd28tSC1JQCMqwYHoR0I9amqiggFzUglEAquKAJSoMuKZIobigWZaDItNsKGyigRkWlZVBFXGRaVmXrQWudOtITRjm6Vdp1xSMqZagycDepAV4CpAUHKXxqSag3Fum2drKiRyackh+YhjiRwR9Olc96jNizjsWuELgAuxyenaunvjs0uD/L/DWvLIyXUV1LZ4B/MjJz/sV/1VzFpOnW8o/4mcROf5WT/wB7UCixwQwpIJ45HIyFJ+UH1I9qJGl0UJW6ikd1KlTgkA9d+1XWSysrGYOUlaENh2T5s+xOwFZDp8Wgaqsem6PwxLPe3GBG7gcxOcE9e3qcCgx7hfW7LTrNre7SZPnLK6DOfrVr4g1CLUdWe5hjKRkBRzdWx3NbJ4q8GNU0OyjnE6TzsgeSNRgKTvyj1x61rO8t1trxrd4issezKaDvz4ZdZu9e8EeHb2+mM1xHHJatITksInKLn35QB9q2WBWoPhF4mh1/wdsLHMS3ejM1lMigA8oPNGxHupxnuVNbhAoPAVXFVAquKCBFDYUYioMKADDeoMKMwobDagWcUvKtOOtLyrQW6dd6SlQc1XKdcg0lIp5qDIAKkBVQBUsUGjPiM4U4v4l1Oz85rX/JVqoNwYk82aCRlIM7x4yVTbdc8qknHWubvEPw3uOFdZl0ya+huGW3S4t7mI/w7iJhlXHqD0z6iu+Nd1bT9B0a61jVbpLSytIzJNK52AHYepPQDua4M8cfEXSeLtcifhnRpNEsII3TyzMWLlmJYhR8sYPXlUdSTQA0+HUtL0GwuJrf8RpN0nmIVTmEbkZIOBkfesv8K2hn4tsr7T3UrBHJ57YwApA5V+vMB+9XXwu4fjuPDe21TXuJ9SsrSOUL5ECDlbnGFX5fmI6bZpzU+GxwutprWn6feQafOSsjEZCnOzMM5XmoNjag63w/iMGA3Oa5M8T5LeTj/V2tseWsvKMdMgDP71uPizj220nQ5ZIZOaZ1wi981zzPK88ks8zFpJWLMT3JOTQbO+HDxCu+BOOo5CBJpt6BBeRs2AFzs+exBPU7b139ZXMd3bRzxH5JFDDcHY/Svn18M1nHqPjHo1hNAlxHOsqvC6giReQkrg9dhX0B0jT7XS7GGxs4RBBEoVIwMBR6CgcFVxXiCpwQQfcV6goRUGFEPvUTQBYUNhRmoTUAmFLyjamSN6DIKBGUbGk5R81PzDY0o6/NQXtAzMFUEk9hXP3jL8R1loMsuk8CQR6vqNvMY7m7mhLWkeAQVQgguwON/wAux61h3xX+K9/c6q/B/DWpzW1hauUvpreQq1xKOqcw35FO2B1OfSud0kl6CaQD05jQZPx54pcXcdpHDxRrNzJbxHmjt7eNY4g3ryDGT7nNYZLblAXKuqFcqXwC32q76JBHfapFa3MyJGwOXlblVfdjg4FJaysUNzJHEpAVyv2oOhvD7VdJuOGNFjtzzvDErmCQ/Jz4xnHfoa2imkLrVjP+OkuL03FuVnZpfKtoF7YUdcdftXFum61qVjZxxWc7RcjEhlO4z2rYGk+M/E8XCt5w7qcdvf2txD5Sy4McqbjqV2YfUUGEcbS3v+YLyyvF5JLSZoioOQCpxsfTvVhJPSspurO41D8RrE4z+JZpSwHqen+1YtJs7D3oL3a2rWWlDW4tSls7qOTy4fKYq5bl3wQQRsetZPwv4qeIemW0VpYcaa5FCilfLNyXUKR0AbOOta/kkeaQu5yT2pq1xDGW5tx1370G+fCvx24k4Kt2s9SkOtac7cwhvJmMsXryPuRn0ORXTHhX4ucI+IcjWmlS3FpqaRea9jdJyuVHVkPRwO+NxnpXz3s5GR/PYZJyAD6VlPh7xPqnC3Elnq+mSBbmyk86EMMrgghkI/5SMgj3oPo6aiTVn4K4isuLOE9N4h0/aC+hEnITkxt0ZD7hgRV3NBF+lQqbdKhQDYUCSjvQJKBWUZpV+u1Ny96VkADUHzivvPubtRJKS8knWRsjJPUn71ehwqIXEdzqaGXIBW3iL9WC/mJA6kVb5olkvo7aRlGZUVmJwACcHetg8F6Romvw3Om3t5cafq3mt5ClsI0echsfzb+h7CgxaHhYW1xFINUf55CsckMYynzBfmDEb77qKxe7s7me4nCnzDHIweRmAyQSM/es74h0DW+DOIYrnVNOle284mGbmLQHJwuG/wCYL2O/6VgmoTzRXd3AUaMmdyynYg8x2NAF4JFjVV5WwN+VgaqgwuCPrS587HMKPFcFoJFcb4xmgyW24msH4ZjsLtXSaAFAsaZ8xR0Oex9aw6Vg8jMBygkkD0qJ614daA9svzcx/l6fWmGIfEfYnLfSgwjCL033qSEu2E6sf2oG4SXkzj5V/c01GzidHzsVxt9ajAiRqA3p0FEJJki5QAATQdVfBVxM01hrXCVxKT5DC+tVJ6BsLIB9+Q/c10aTXC/w065/gPizocryFIbyZrOYk7cso5R/q5a7nOe/Wg9moGqk7VBiOlBB6E4GDmiPQpPyGgWlIxSrnejybil360Hzw8i+1GeS/tNMuXtldBziFmTOf5jjFXDWrl7ucTW8iJcQEtH5DBRHhsDGOnTGPcVnPAN1xzpvCtjdjh2+u9L+b8OLeZOZ0JOW8rm5sb9cb1kF/rOgaj5cGq8ONZOR8xvdMMJz/wBfLj96APhf4hniK3bhjiLyjPGOUGQBklA9jWv/ABn4MuuGdebUzJNd6bqLloZ33Kv1Mbn1HY9x9DWy9B8OOB7rV7PVrK4uLdoDzCGG5Bjb7nO30NbJ4g0bTdX4Wu9J1C2Wa1uY/K/indCPyuP6lO4NBxgWymw+1LyNnOOg/vV04t0a/wCG9cuNGvkIlhbCuBtIh/K6+oIqzsQBy+n96CFeHWvVOHHmrnpnNAeU8gxnoMUSzAUczHBP9qWlbmf71VZuU9M0F6g5SCwVmA7qM1R5AHXAY4J7dKhot8rTiJ2K56UzqEZS7JPXPbvQXCwma3lS6t2kWWAiRGCHZgcg7e4r6IcL6vBr3DOma3burx31pHOCpyMsoJH2OR9q+c8UjRRFiSMH1rt74ZNRGpeC2iMDk2zTWx/7ZCR+zCg2STUDUzQ3JFBQ9KE/5T9KmTtUG3U/SgRc4BNAc70dt1paT81BwXwNxdrGmFra2ns8pGBGtxlS+CByhh7etZ7YeIOvLdq11p06hsH/AIeUSI3thsVo9z12zRLTUb6xlElndzQkdOVtv06UHT+k63p+qSZ/w5LSQ/mY2yxk/pWRWsknlCHzjJCDlBnIGfrXOvCXiXcWc6LrMKyopHLNEgDD6joa2UfEzhyPSJLy2vYXkVCyQbhiewwelBhfxB39rfcdJYLystharE7DqHYljv7AitZT6ZIql4nV4wM+9NajfT6jqNxqF25ae4kaSRvUk5oBlORGp6+9AtdWM9uiuQHVuhTf9aCoKZLAg+4q8u3Msi5wOQUjFMVt281FlUvygN/tQIg5OaIiHl5ioYd8HcUzLBGkiFQeRjsQelAJ5JDIny4fBFBONOUpIp2zsau8c7S8vOASvQ0vbpEedOTAIyV7USOPymYD0+U0DFy+UA3/APddhfBhcGTwnu4CT/A1aUAf9UaGuOZm5hv02H7V1n8EM5fgfiCAtkR6lGw/7ov/AM0HQDGhPU2NQagjtioE7H3qbdKGehoEsjmAPSl71lWYqgGBRn/NSW7Emg+brHY70Bzk0WTqcEEeooBoKE1KPlDBienbFQNeHegP5g7Gi2XzS8x9aTFMW0yRuCc4oLh1aU5yCCKSuPltIV+pP3ptWXl5wcA70pesDgAADsB2oG4PntwpXORtntSkiZmmQDqM49803bH+Gh9BSzrzagBjqAaB7HlTr7oBTJGGAYHkZQOtAuh/EQ5OeUUeNfMg2HzIaAVzG0WCMsCdiK6q+BlubhXic9vx8H/xNXLiuMhGQspGcdxXbXwz8E3XBnh6zajE1vfatOL2WBusK8gVFb+rG5HbOO1BtFqGxOKkx3qBPago5JGxxQ2OM5OakxoLmgXkPLEze2BSWcU1eNhVX1OaTfqKDQ/xSw+EmkaXcJdaFaPxdcx81uunnyHTm6Szcvy8vcAjLew3rkwirpxVr2rcTa/d67rV29zf3b88sh29gAOwAwAOwFWvmPeg8a8vQ/SvZp+AWY0O4MgT8U0yiIlTnl74PSgt9TRMn2qkmzYqUZBAXOKBiNuZAB+VenvQ5x8wo0YUDA3obDmkx2FAxGSiL+9ekAF2jj/l/wB6odgKjdkrJCf6N/1oHpssyk56U5YjJIPQ7UvCQ6Ke4FbC8DfD294+4nFmokh0y2Ik1C5X+ROyL/W3Qem57UGd/Cz4XDXtfHGutW2dHsHxZxSLtc3Cnrg9UQ7+7YHY11o7ZPXJPeldLsrPStJttN0+2jtbS1jEUMMYwqKOgH/9vTCDbPrQRahE9qK9CfrQQNBc70VulAY70CtyeaTHpSznejyDBZj3NKyH5qDirjzw4c6veTcNxfIZCyWed+U74Q/7Vq+aKSGVo5UZHUkMrDBBFdV3A/D8Q2mT0I3r2q8L6Rd29xBfaXb3CvIXUtEMgdyD160HKNFMg/DJGAQwdmJzscgAf2NbH4v8KL+zk8zQHkvy3zfhOT+LGv16H+9a3uIJrad7e4ikhmjYq8cilWUjqCD0NAMnJya8Rg4qqDmcD1NEMZLGgpFKUO+4o8bIdwdzSxQ1TBG9A6zAiiTrzwRuOxwaVt7hYx86B/rRlvIzEytGSCc4FBeNDs5r+8sbCDee7nSCIerMwUfua+hfAfB+j8DcNQaBo0PLFF800rbvPKfzSMe5Pb0GAK4s+F3SP8c8ctB505obMtfOMZAESEj/AFFa7vkJ5utBMbqKpnAxUQaoTQeY0NzXi1BlYnYUFXal5GojHbGaXkI39aAMp3pKY/NTMppORhzUGjuLI2g1SKZmywUb/enrGaS5dF89nGAvKSf0H6UbjOw5pXUYZk3AHbHUUDgCJLzVobeQbcpJOPsM0A+XUrm/jNncw2dlcxiS6u0I8xfVATuMdAB9SatPH/BmjcQWXPHarFDZwlIWCfMxySWZhud/XvWScU6La6bqHmWsQV1k+Y+oNMF1ktNPthv+LkRGA6FclmP6A0HLXHnC3+VdbSyNx5rFFcrj8pIzjNWFBsDWd+Ok/wCK43vpl6CdlH0VQP7k1g0e4ANAJlIcjFe5D6bURutSTt70CkkZVvaqwjLFPUbfWmp4zj2oMqGMpIoxg/vQdQ/AroavdcQ8TSAExQRWEXqCzF3/AGVK6hkO9aC+B6wSDw+1vUg5LXWqCLl7KI4wf3Mh/St8uwLdaAg6V6oc221RkYkYoKOwztQzXqi7UEHNLyneiuRQJGoFpjuT60nKw5qZnOTSMwy3WgwLiS0mtuS7ZC0ZJVhjt61bvDlli4vSJCuSjcnNWxuMbGNtOLgc/I4bIHYjetYaOG0zjawkYFVMpGSOxoMm8R1Rb8ELlW2Y52BqxaFItxrllGCStlYXFwwz/MflH7E1kvFoD67dKq7BcFT/AHrDeHI5I7bibUBkCG08oH02YkfuKDnjxJbzr0XTfmnlmf8AVgaxmMbemRWWeJ0flz2UOx5Y3z+orEUOFOSAaDzbmpY2GBVOoJqeMoOuRQVc5jz3zU5og9uoGAxH60OLJXp8ud6vXD2h6rxHqltpGiWMt7ezHlSKIb+5JOwAG5J2FB2J8I2nmw8D9NkdeVry7ubkn1HPyA/olbPO7HBrHvCrTZ9D8LeGtHurf8NdW2nRxzxEbo+5YH3yayEbGgKpPLv1qj9c1FWJ61RmyKCLtQnIzmvO2TQ3NBR3paRsmpuTQW3Oc0C07MG22pWRvmoszZJ3pVzk0Fzjjhu9NeNn851TDjmya1dxxpr27WtygYtE3MDjtW11tIIvLmgblk5fzAdc0jqWk2utWrxyMAW3RgMEHofrQa64i1Vh+E1TmYm7teUn1dNmH1wQatlhdJD4e368uZdQvRHn1/Lt/wCIP6j1pni/Rrqy4f1DSpQDLaOLu0fs2+GX7jIqxxyi507hsL8scqzzhT1wXVc/6SPtQaj8YLZItUhRgRgkbjoCP/qsCkt0JyrDbtW4/HjTgsK3JwGUxj6jcf71p5gfLDbDI3oANDIo/KhosKvkIQAayHhjhHXeIHRbG3Co3SSQ4B9/U1uzw/8AAGz1B4pdf1iYKT80VonKT/3N/wCqDnUQOqqoX5mJxgf2roz4T/D3WLLiCTi7VLaaztooGitUlUq87OMFuU7hQM7nqTW7eGfDLgnhh0k0rh60WbG1xMPOlPvzNnB+mKyiAcqkdgTigJXh71SvUHiQNyaE0mdqkx7UE0FGNQY1VjUGyVoIOwPQ0BzhTk9q90Zh96HOcRMaBOQ96VdznrRpWwNqRlchthQf/9k=	t	t	2026-10-31 23:14:59.049479+07	2026-10-31 23:25:23.279929+07	c63766c2-5fc4-4d11-873d-7e9d4622fcd5
\.


--
-- TOC entry 5558 (class 0 OID 25371)
-- Dependencies: 237
-- Data for Name: moderation_actions; Type: TABLE DATA; Schema: biodiversity; Owner: postgres
--

COPY biodiversity.moderation_actions (id, observation_id, moderator_user_id, action, reason, created_at) FROM stdin;
\.


--
-- TOC entry 5557 (class 0 OID 25353)
-- Dependencies: 236
-- Data for Name: observation_media; Type: TABLE DATA; Schema: biodiversity; Owner: postgres
--

COPY biodiversity.observation_media (id, observation_id, object_key, caption, created_at) FROM stdin;
\.


--
-- TOC entry 5556 (class 0 OID 25324)
-- Dependencies: 235
-- Data for Name: observations; Type: TABLE DATA; Schema: biodiversity; Owner: postgres
--

COPY biodiversity.observations (id, user_id, species_key, scan_id, latitude, longitude, observed_at, notes, visibility, status, created_at, updated_at) FROM stdin;
b664a39a-133d-4ce6-8de6-f07f6952287b	32da1658-df3e-482e-98d9-5f6cd79f8834	grape	\N	10.774100	106.697800	2026-10-31 21:45:17.894109+07	Cây nho (Vitis vinifera) là loài cây leo thân gỗ thuộc họ Nho (Vitaceae). Quả nho mọc thành chùm lớn với hai nhóm màu phổ biến là nho tím/đỏ và nho xanh, giàu chất chống oxy hóa polyphenol, resveratrol và vitamin C.	public	pending	2026-10-31 21:45:17.894109+07	2026-10-31 21:45:17.894109+07
13fbe9ed-3f71-48ad-ac6d-665495cef00c	c63766c2-5fc4-4d11-873d-7e9d4622fcd5	ri_chicken	\N	10.774100	106.697800	2026-10-31 23:16:22.146616+07	Gà Ri là giống gà bản địa Việt Nam, thường có vóc dáng nhỏ, khả năng kiếm ăn tốt và thích nghi với điều kiện chăn nuôi nông hộ. Màu lông và đặc điểm ngoại hình có thể thay đổi giữa các dòng.	public	pending	2026-10-31 23:16:22.146616+07	2026-10-31 23:16:22.146616+07
\.


--
-- TOC entry 5554 (class 0 OID 25293)
-- Dependencies: 233
-- Data for Name: species; Type: TABLE DATA; Schema: biodiversity; Owner: postgres
--

COPY biodiversity.species (species_key, common_name, scientific_name, local_name, color_description, habitat_description, distribution_description, warning_text, description, conservation_status, created_at, updated_at) FROM stdin;
owl	Owl — Cú	\N	\N	Lông thường nâu, xám, đen hoặc trắng đốm; giúp ngụy trang trên thân cây và vỏ cây.	\N	Gần toàn cầu; rừng, đồng cỏ, sa mạc và đô thị tùy loài, nhiều loài hoạt động ban đêm.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Cú là nhóm chim săn mồi có mắt hướng về phía trước và thính giác tốt; nhiều loài hoạt động ban đêm. Chúng săn chuột, côn trùng, chim nhỏ hoặc con mồi phù hợp với từng loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
corn	Corn — Ngô (bắp)	\N	\N	Lá xanh dài; bắp mang hạt vàng, trắng hoặc nhiều màu tùy giống.	\N	Có nguồn gốc Trung Mỹ; được trồng toàn cầu ở vùng có mùa sinh trưởng phù hợp.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Ngô là cây lương thực thuộc họ Hòa thảo, tạo bắp chứa nhiều hạt; cây được dùng làm thực phẩm, thức ăn chăn nuôi và nguyên liệu công nghiệp.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
gaur	Gaur — Bò tót	\N	\N	Lông nâu sẫm đến đen; chân thường sáng màu hơn và con đực có bướu vai rõ.	\N	Nam Á và Đông Nam Á; rừng nhiệt đới, rừng hỗn giao và đồng cỏ ven rừng.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Bò tót là loài bò hoang lớn sống ở các khu rừng Nam Á và Đông Nam Á. Chúng ăn cỏ, lá và chồi non, thường di chuyển theo nhóm nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
goby	Goby — Cá bống	\N	\N	Màu xám, nâu, vàng hoặc có đốm sọc để ngụy trang gần đáy; màu phụ thuộc loài.	\N	Biển, nước lợ hoặc nước ngọt tùy loài; đáy cát, bùn, rạn hoặc thảm thực vật thủy sinh.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá bống là nhóm cá đa dạng, nhiều loài sống gần đáy biển hoặc ở nước ngọt, nước lợ; chúng thường ẩn trong cát, bùn hoặc khe đá và ăn sinh vật nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
hawk	Hawk — Diều hâu (nhóm chim săn mồi)	\N	\N	Lông nâu, xám hoặc màu quế, thường có vằn ở bụng; mỏ cong và móng vuốt khỏe.	\N	Nhiều vùng trên thế giới; rừng, đồng cỏ, vùng núi và cảnh quan nông nghiệp.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Hawk là tên gọi chung cho một số nhóm chim săn mồi hoạt động ban ngày. Chúng có thị lực tốt, móng vuốt khỏe và săn chim nhỏ, thú nhỏ hoặc con mồi khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
kelp	Kelp — Tảo bẹ	\N	\N	Tản rong nâu ô-liu đến nâu vàng, thường có phiến dài và thân bám chắc.	\N	Rong nâu lớn thường sống ở biển mát và lạnh, bám đá ở vùng ven bờ.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Tảo bẹ là tên gọi cho các loại rong nâu lớn sống ở biển; một số loài tạo thành rừng tảo dưới nước, cung cấp nơi trú ẩn và thức ăn cho sinh vật.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
lily	Lily — Hoa lily (hoa loa kèn)	\N	\N	Hoa lớn màu trắng, vàng, cam, hồng hoặc đỏ; lá xanh mọc dọc thân.	\N	Các loài Lilium bản địa chủ yếu ở vùng ôn đới Bắc bán cầu; được trồng làm cảnh nhiều nơi.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Lily là tên gọi phổ thông có thể chỉ các loài thuộc chi Lilium hoặc những cây hoa khác được gọi là lily. Nếu chỉ Lilium, cây mọc từ thân hành và có hoa lớn; cần xác nhận loài để tránh nhầm với hoa súng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
myna	Myna — Chim sáo	\N	\N	Lông thường nâu sẫm hoặc đen; đầu có thể đen bóng, mỏ và chân thường vàng.	\N	Nam Á và Đông Nam Á; rừng thưa, vườn, đồng ruộng và khu dân cư.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Chim sáo là tên gọi cho một số loài thuộc nhóm sáo, thường kiếm ăn trên mặt đất và trên cây bằng côn trùng, quả và thức ăn đa dạng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
scad	Scad — Cá nục	\N	\N	Thân bạc ánh kim, lưng xanh xám và đuôi chẻ sâu.	\N	Vùng biển nhiệt đới và cận nhiệt đới; nhiều loài sống thành đàn ven bờ và ngoài khơi.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Scad là tên tiếng Anh cho nhiều loài cá biển thuộc nhóm cá khế, thường sống thành đàn. Chúng là nguồn thực phẩm và mắt xích thức ăn cho các loài cá săn mồi lớn hơn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
cobia	Cobia — Cá bớp	\N	\N	Lưng nâu sẫm, bụng bạc nhạt; thân thuôn dài và cá non có thể có sọc tối.	\N	Biển nhiệt đới và cận nhiệt đới; quanh rạn, phao nổi, xác tàu và cửa sông.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá giò/cobia (Rachycentron canadum) là cá biển thân dài, thường sống đơn lẻ hoặc theo nhóm nhỏ ở vùng nhiệt đới và cận nhiệt đới. Loài ăn cá và động vật không xương sống, đồng thời được nuôi thương phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
egret	Egret — Cò trắng	\N	\N	Lông chủ yếu trắng; mỏ và chân có thể vàng, đen hoặc xám tùy loài.	\N	Nhiều châu lục; vùng đất ngập nước, đồng ruộng, cửa sông và bờ hồ.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Cò trắng là tên chung cho nhiều loài chim lội nước có bộ lông trắng, chân dài và mỏ nhọn. Chúng kiếm cá, ếch và động vật thủy sinh nhỏ ở ruộng, đầm lầy và vùng nước nông.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
loach	Loach — Cá chạch	\N	\N	Thân dài màu nâu, vàng hoặc xám, thường có đốm; nhiều loài có râu quanh miệng.	\N	Sông, suối, hồ và vùng bùn nước ngọt ở châu Á và châu Âu tùy nhóm.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá chạch là tên gọi cho nhiều loài cá đáy có thân thuôn, thường sống trong bùn, khe đá hoặc dòng nước chậm. Chúng ăn động vật không xương sống nhỏ và chất hữu cơ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
lotus	Lotus — Hoa sen	\N	\N	Lá xanh tròn; hoa thường hồng hoặc trắng với nhiều cánh xếp lớp.	\N	Sen bản địa châu Á, mọc ở ao hồ và vùng nước nông có bùn.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Sen là cây thủy sinh có lá tròn và hoa nổi bật; hạt, củ và các bộ phận khác được dùng làm thực phẩm ở nhiều nơi.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
saola	Saola — Sao la	\N	\N	Lông nâu sẫm, mặt có vệt sáng; sừng dài, thẳng và gần song song.	\N	Dãy Trường Sơn thuộc Việt Nam và Lào; rừng ẩm thường xanh ở địa hình núi.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Sao la là thú móng guốc cực kỳ hiếm được phát hiện ở dãy Trường Sơn của Việt Nam và Lào; chúng có cặp sừng thẳng gần song song và đang bị đe dọa nghiêm trọng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sedge	Sedge — Cói (họ Cói)	\N	\N	Thân và lá xanh; cụm hoa thường xanh nâu, vàng nâu hoặc nâu tùy loài.	\N	Họ Cói phân bố rộng; thường mọc ở bãi ẩm, đầm lầy, bờ hồ và nhiều sinh cảnh trên cạn.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Cói là tên gọi chung cho nhiều cây thuộc họ Cói, thường mọc ở đất ẩm, đầm lầy và ven nước. Chúng có vai trò trong sinh cảnh đất ngập nước và một số loài được dùng làm vật liệu đan lát.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
shrew	Shrew — Chuột chù	\N	\N	Lông nâu xám hoặc nâu sẫm, bụng nhạt; mõm nhọn và mắt nhỏ.	\N	Nhiều vùng trên thế giới; thường sống ở lá mục, đất ẩm, đồng cỏ hoặc rìa rừng.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Chuột chù là nhóm thú có vú nhỏ, mõm nhọn và trao đổi chất cao; chúng thường ăn côn trùng cùng các động vật không xương sống nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
skink	Skink — Thằn lằn bóng	\N	\N	Vảy bóng màu nâu, đồng, đen hoặc có sọc; màu phụ thuộc loài và tuổi.	\N	Nhiều châu lục; rừng, đồng cỏ, đất đá, vườn và lớp lá mục.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Thằn lằn bóng là nhóm bò sát có thân thuôn, vảy trơn và chân thường ngắn. Chúng sống trong lá mục, bụi cây hoặc khe đá và ăn côn trùng cùng động vật nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
snail	Snail — Ốc	\N	\N	Vỏ xoắn có thể nâu, vàng, trắng hoặc có vân; màu thân mềm tùy loài.	\N	Trên cạn, nước ngọt hoặc biển tùy nhóm; thường sống ở nơi ẩm hoặc bám trên bề mặt cứng.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Ốc là tên gọi chung cho nhiều loài thân mềm chân bụng, thường có vỏ xoắn nhưng cũng có nhóm không có vỏ ngoài rõ rệt. Chúng có thể sống trên cạn, nước ngọt hoặc biển và ăn thực vật, tảo hay thức ăn khác tùy loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
squid	Squid — Mực ống	\N	\N	Thân thường trắng hồng, nâu đỏ hoặc xám; sắc tố da đổi nhanh để ngụy trang.	\N	Biển toàn cầu, từ vùng ven bờ đến biển khơi; độ sâu tùy loài.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Mực ống là động vật thân mềm biển có thân dài, nhiều xúc tu và di chuyển bằng cách phụt nước. Chúng săn cá nhỏ, giáp xác và các sinh vật biển khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
whale	Whale — Cá voi	\N	\N	Da xám, đen, trắng hoặc có mảng tương phản tùy loài; sắc độ có thể đổi theo tuổi.	\N	Đại dương toàn cầu; nhiều loài di cư giữa vùng kiếm ăn và vùng sinh sản.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Cá voi là nhóm thú biển thở bằng phổi và phải nổi lên lấy không khí; tùy loài, chúng ăn sinh vật phù du, cá hoặc mực và giữ vai trò quan trọng trong hệ sinh thái biển.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
bamboo	Bamboo — Tre	\N	\N	Thân xanh khi non, ngả vàng hoặc nâu khi già; lá hẹp màu xanh.	\N	Châu Á, châu Phi và châu Mỹ; nhiều loài được trồng ở vùng nhiệt đới và cận nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Tre là nhóm thực vật thân cỏ hóa gỗ thuộc họ Hòa thảo, thường mọc thành bụi với thân có đốt. Tre được dùng làm vật liệu xây dựng, đồ gia dụng và thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
bulbul	Bulbul — Chim chào mào (nhóm bulbul)	\N	\N	Lông thường nâu, xám hoặc đen; một số loài có mào hoặc vùng dưới đuôi tương phản.	\N	Chủ yếu châu Phi và châu Á; rừng thưa, vườn, bụi cây và cảnh quan nông nghiệp.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Chào mào và các loài bulbul thuộc họ Pycnonotidae là chim đậu cỡ nhỏ đến trung bình, thường ăn quả và côn trùng. Tên bulbul bao gồm nhiều loài nên đặc điểm mào, màu sắc và phân bố tùy loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
cactus	Cactus — Xương rồng	\N	\N	Thân xanh mọng nước, thường có gai; hoa và hình dạng thay đổi theo loài.	\N	Phần lớn có nguồn gốc châu Mỹ; thường sống ở vùng khô hạn hoặc bán khô hạn.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Xương rồng là nhóm thực vật thuộc họ Cactaceae, phần lớn có nguồn gốc châu Mỹ và thích nghi với môi trường khô. Thân thường mọng nước, lá biến đổi thành gai ở nhiều loài để giảm mất nước.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
diatom	Diatom — Tảo khuê	\N	\N	Tế bào thường vàng nâu dưới kính hiển vi do sắc tố phụ, dù có diệp lục.	\N	Nước ngọt, biển và môi trường ẩm trên toàn cầu; sống nổi hoặc bám trên bề mặt.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Tảo khuê là vi tảo có thành tế bào chứa silica, phổ biến trong nước ngọt và biển; chúng quang hợp và là nền tảng của nhiều chuỗi thức ăn thủy sinh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
dugong	Dugong — Bò biển	\N	\N	Da xám nâu, thân hình thoi và đuôi chẻ ngang.	\N	Vùng biển ven bờ nông từ Ấn Độ Dương đến Tây Thái Bình Dương, nơi có thảm cỏ biển.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Bò biển (Dugong dugon) là thú biển ăn cỏ biển, sống ở vùng biển nhiệt đới ven bờ có thảm cỏ biển. Loài này bị đe dọa bởi mất sinh cảnh, mắc lưới và tác động từ hoạt động của con người.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
ferret	Ferret — Chồn sương	\N	\N	Lông thường kem hoặc vàng nhạt; chân, đuôi và mặt có thể sẫm hơn.	\N	Dạng chồn châu Âu đã thuần hóa; chủ yếu sống trong điều kiện nuôi của con người.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Chồn sương (Mustela putorius furo) là dạng thuần hóa của chồn châu Âu, có thân dài và chân ngắn. Loài là động vật ăn thịt, thường được nuôi làm thú cưng ở một số quốc gia.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
ginger	Ginger — Gừng	\N	\N	Lá xanh dài; thân rễ vàng nhạt đến vàng nâu với mùi thơm.	\N	Vùng nhiệt đới châu Á; được trồng ở vườn gia vị và trang trại tại nơi ấm ẩm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Gừng là cây thân thảo có thân rễ thơm, được dùng làm gia vị và nguyên liệu chế biến thực phẩm; cây phát triển tốt trong khí hậu ấm, ẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
hornet	Hornet — Ong vò vẽ	\N	\N	Thân thường vàng cam kết hợp đen hoặc nâu sẫm; eo hẹp và cánh trong mờ.	\N	Nhiều vùng ôn đới và nhiệt đới; tổ ở cây, bụi rậm, mái nhà hoặc hốc đất.	Có thể gây thương tích hoặc ngộ độc; không chạm hay tự bắt, giữ khoảng cách và liên hệ người có chuyên môn khi cần.	Ong vò vẽ là nhóm ong lớn thường làm tổ bằng vật liệu giống giấy. Chúng săn các côn trùng khác và có thể đốt khi tổ bị đe dọa, vì vậy nên giữ khoảng cách với tổ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
orchid	Orchid — Hoa lan	\N	\N	Hoa đa dạng về màu, gồm trắng, vàng, hồng, tím và các kiểu phối màu.	\N	Họ Lan phân bố gần toàn cầu, đặc biệt phong phú ở vùng nhiệt đới; sống trên cây, đất hoặc đá.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Lan là tên chung của họ Orchidaceae, một họ thực vật có hoa rất đa dạng. Lan có thể mọc bám trên cây, trên đất hoặc đá; hình dạng hoa và yêu cầu sinh trưởng khác nhau đáng kể giữa các loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
oriole	Oriole — Chim vàng anh	\N	\N	Nhiều loài có lông vàng tươi kết hợp đen; con cái thường xanh ô-liu hoặc vàng nhạt.	\N	Các loài phân bố ở châu Âu, châu Á, châu Phi hoặc Australia tùy nhóm; thường sống ở tán rừng.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Vàng anh là nhóm chim thường có bộ lông vàng nổi bật, sống trên cây và ăn quả, côn trùng hoặc động vật nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
pigeon	Pigeon — Chim bồ câu	\N	\N	Lông thường xám, trắng, nâu hoặc pha nhiều màu; cổ có thể ánh xanh tím.	\N	Các loài bồ câu phân bố rộng; bồ câu nhà thường sống cùng con người ở đô thị và nông thôn.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Bồ câu là nhóm chim có thân chắc, cổ ngắn và khả năng định hướng tốt; chúng ăn chủ yếu hạt và các nguồn thức ăn khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
rotala	Rotala — Cây luân thảo (Rotala)	\N	\N	Lá xanh lục, đôi khi hồng hoặc đỏ dưới ánh sáng mạnh; thân mảnh và phân nhánh.	\N	Chủ yếu châu Á nhiệt đới; bờ nước, ruộng ẩm hoặc thủy vực.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Rotala là chi thực vật thủy sinh hoặc bán thủy sinh thuộc họ Lythraceae, nhiều loài phổ biến trong bể thủy sinh. Lá và màu sắc thay đổi theo loài, ánh sáng và điều kiện dinh dưỡng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
anchovy	Anchovy — Cá cơm	\N	\N	Thân nhỏ màu bạc, lưng xanh xám và bụng trắng bạc.	\N	Nhiều vùng biển và cửa sông; thường tụ đàn ở tầng nước mặt ven bờ hoặc ngoài khơi.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá cơm là tên chung cho nhiều loài cá nhỏ thuộc họ Engraulidae, thường sống thành đàn ở vùng biển ven bờ. Chúng ăn sinh vật phù du và là nguồn thức ăn quan trọng cho cá lớn, chim biển và động vật biển khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
anubias	Anubias — Cây ráy thủy sinh (Anubias)	\N	\N	Lá dày, xanh đậm và bóng; thân rễ thường xanh nâu.	\N	Châu Phi nhiệt đới; bờ suối, nơi ẩm và có thể bám đá hoặc gỗ.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Anubias là chi cây thủy sinh có lá dày, thường mọc ở nơi ẩm hoặc ven suối; nhiều loài được trồng trong bể cá nước ngọt.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
bulrush	Bulrush — Cỏ lác/cỏ nến (tên nhóm)	\N	\N	Thân và lá xanh, cụm hoa thường nâu sẫm; hình dạng tùy nhóm thực vật.	\N	Các nhóm gọi là bulrush thường mọc ở đầm lầy, bờ ao hồ và vùng nước nông.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Bulrush là tên tiếng Anh được dùng cho một số cây thân cỏ mọc ở đất ngập nước; các nhóm thực vật có thể khác nhau theo vùng. Cần tên khoa học để xác định chính xác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
cassava	Cassava — Cây sắn (khoai mì)	\N	\N	Lá xanh chia thùy chân vịt; vỏ củ nâu, thịt củ trắng hoặc vàng tùy giống.	\N	Có nguồn gốc Nam Mỹ, hiện được trồng rộng rãi ở vùng nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Sắn/khoai mì (Manihot esculenta) là cây trồng nhiệt đới cho củ giàu tinh bột. Củ và lá cần được chế biến đúng cách vì mô cây tươi có thể chứa hợp chất sinh cyanide.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
cattail	Cattail — Cây hương bồ (cỏ nến)	\N	\N	Lá dài màu xanh; cụm hoa cái hình trụ thường nâu sẫm khi trưởng thành.	\N	Vùng đất ngập nước ôn đới và nhiệt đới; bờ hồ, đầm lầy và mương.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Cattail là nhóm thực vật đất ngập nước có lá dài và cụm hoa hình trụ đặc trưng. Chúng thường mọc ở bờ ao, hồ và đầm lầy, tạo nơi trú ẩn cho động vật.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
cricket	Cricket — Dế	\N	\N	Thân nâu, đen hoặc xanh; chân sau khỏe để nhảy và râu dài.	\N	Trên cạn ở đồng cỏ, vườn, ruộng và lớp lá mục; sinh cảnh tùy loài.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Dế là côn trùng có chân sau khỏe để nhảy; nhiều con đực phát ra tiếng bằng cách cọ xát cánh. Chúng ăn thực vật và chất hữu cơ, một số loài cũng ăn động vật nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
enhalus	Enhalus — Cỏ biển Enhalus	\N	\N	Lá dài màu xanh lục, mọc thành cụm dưới nước biển.	\N	Vùng biển nông nhiệt đới Ấn Độ Dương–Tây Thái Bình Dương; nền cát bùn.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Enhalus là chi cỏ biển có lá dài, phát triển ở vùng biển nông và tạo thành thảm cỏ cho cá cùng các động vật đáy.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
firefly	Firefly — Đom đóm	\N	\N	Thân thường nâu đen; cơ quan phát sáng ở phần bụng có thể ánh vàng xanh.	\N	Nhiều vùng trên thế giới; thường ở nơi ẩm có thảm thực vật và môi trường thích hợp cho ấu trùng.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Đom đóm là nhóm bọ cánh cứng, nhiều loài phát sáng nhờ phản ứng sinh hóa; ánh sáng giúp chúng giao tiếp và tìm bạn giao phối.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
ladybug	Ladybug — Bọ rùa	\N	\N	Cánh cứng đỏ, cam, vàng hoặc đen, thường có đốm tương phản.	\N	Phân bố rộng; sống trên cây, cỏ, vườn và ruộng, thường nơi có rệp làm thức ăn.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Bọ rùa là nhóm bọ cánh cứng thường có màu sắc nổi bật và các đốm trên cánh cứng. Nhiều loài ăn rệp và góp phần kiểm soát sinh vật gây hại cây trồng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
mugwort	Mugwort — Ngải cứu	\N	\N	Lá xanh xẻ thùy, mặt dưới thường có lông trắng bạc; thân xanh hoặc ánh tím.	\N	Nhiều vùng ôn đới và cận nhiệt đới Bắc bán cầu; thường mọc ở nơi có nắng và đất bị xáo trộn.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Mugwort là tên gọi thường dùng cho một số loài thuộc chi Artemisia, có lá thường xẻ thùy và mùi thơm đặc trưng. Một số loài được dùng trong ẩm thực hoặc y học dân gian; công dụng phụ thuộc vào loài và cách dùng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
muntjac	Muntjac — Hoẵng (mang)	\N	\N	Lông nâu đỏ hoặc nâu xám; con đực có gạc ngắn và răng nanh lộ rõ.	\N	Nam Á và Đông Nam Á; rừng, bụi rậm và vùng ven rừng.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Muntjac là nhóm hươu nhỏ sống trong rừng và bụi rậm; chúng ăn lá, chồi non và quả, đồng thời phát ra tiếng kêu cảnh báo ở một số loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
octopus	Octopus — Bạch tuộc	\N	\N	Da có thể đổi từ nâu, đỏ, xám đến gần trắng; màu và hoa văn đổi nhanh để ngụy trang.	\N	Các đại dương trên thế giới; thường trú trong khe đá, hang đáy biển hoặc rạn san hô.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Bạch tuộc là động vật thân mềm thuộc lớp Cephalopoda, có tám tay với giác hút và khả năng ngụy trang. Chúng sống ở biển, săn cua, động vật thân mềm và cá nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
perilla	Perilla — Tía tô	\N	\N	Lá xanh hoặc tím, mép có răng cưa; thân có thể xanh hoặc tím đỏ.	\N	Đông Á; được trồng trong vườn rau và đôi khi mọc tự nhiên ở đất canh tác.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Tía tô (Perilla frutescens) là cây thân thảo có lá thơm, thường màu xanh hoặc tím. Lá được dùng làm rau gia vị và trong một số món ăn truyền thống.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
pomfret	Pomfret — Cá chim	\N	\N	Thân dẹt màu bạc hoặc xám ánh kim; một số loài có vây tối màu.	\N	Biển nhiệt đới và cận nhiệt đới; vùng ven bờ đến ngoài khơi tùy loài.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá chim là tên gọi thông dụng cho nhiều loài cá biển có thân dẹt; chúng được khai thác và sử dụng làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
scallop	Scallop — Sò điệp	\N	\N	Vỏ hình quạt với gờ tỏa tia; màu kem, nâu, hồng hoặc tím tùy loài.	\N	Đáy biển từ vùng ven bờ đến sâu hơn tùy loài; nền cát, bùn hoặc đá.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Sò điệp là nhuyễn thể hai mảnh vỏ sống trên hoặc vùi một phần trong nền đáy biển. Một số loài có thể bơi bằng cách đóng mở vỏ và được khai thác làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sparrow	Sparrow — Chim sẻ	\N	\N	Lông nâu xám, lưng có vệt sẫm, bụng nhạt; con đực một số loài có mảng đen ở họng.	\N	Phân bố rộng; nhiều loài sống gần con người, đồng ruộng, bụi cây và đô thị.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Chim sẻ là nhóm chim nhỏ thường sống gần khu dân cư, đồng ruộng và bụi cây; chúng ăn hạt và côn trùng tùy mùa.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sunbird	Sunbird — Chim hút mật	\N	\N	Con đực nhiều loài có lông óng ánh tím, xanh hoặc đỏ; con cái thường xanh ô-liu hoặc nâu.	\N	Châu Phi, Nam Á và Đông Nam Á; cây có hoa trong rừng, vườn và vùng cây bụi.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Chim hút mật là nhóm chim nhỏ có mỏ thích nghi để lấy mật hoa; chúng cũng ăn côn trùng và có thể góp phần thụ phấn cho thực vật.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
swallow	Swallow — Chim én	\N	\N	Lưng xanh đen hoặc nâu sẫm, bụng trắng kem hoặc đỏ nhạt; cánh dài nhọn.	\N	Phân bố ở phần lớn châu lục; bay bắt côn trùng trên khoảng không mở và làm tổ nơi được che chắn.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Chim én là nhóm chim bay nhanh, có cánh dài và nhọn, thường bắt côn trùng ngay trên không. Chúng làm tổ ở các vị trí được che chắn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
termite	Termite — Mối	\N	\N	Mối thợ thường trắng kem; cá thể sinh sản có thể nâu sẫm, mối lính có đầu phát triển rõ.	\N	Phân bố toàn cầu, đặc biệt phong phú ở vùng nhiệt đới; tổ ở đất, gỗ hoặc cấu trúc thực vật.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Mối là côn trùng sống theo đàn có tổ chức xã hội. Nhiều loài phân giải gỗ và vật liệu chứa cellulose, góp phần tuần hoàn chất hữu cơ nhưng cũng có thể gây hại cho công trình.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
tilapia	Tilapia — Cá rô phi	\N	\N	Vảy xám bạc, ô-liu hoặc đen; sọc dọc có thể rõ ở cá non.	\N	Nhóm cá có nguồn gốc chủ yếu châu Phi và Trung Đông; hiện được nuôi ở nước ngọt và nước lợ nhiều nơi.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá rô phi là tên chung cho nhiều loài cá thuộc nhóm tilapia, có nguồn gốc chủ yếu từ châu Phi. Chúng thích nghi tốt với nuôi trồng thủy sản và ăn tạp; một số loài có thể trở thành loài xâm lấn khi thoát ra tự nhiên.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
zostera	Zostera — Cỏ biển Zostera	\N	\N	Lá dải xanh lục mọc từ thân rễ bò dưới nền cát hoặc bùn biển.	\N	Vùng biển ôn đới và cận nhiệt đới; nền cát bùn vùng ven bờ.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Zostera là chi cỏ biển có lá dài dạng dải, mọc chìm ở vùng biển ôn đới và một số vùng ấm. Thảm cỏ biển cung cấp nơi sinh sản, kiếm ăn cho nhiều loài và lưu giữ carbon trong trầm tích.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
amaranth	Amaranth — Rau dền	\N	\N	Lá xanh hoặc đỏ tím; cụm hoa nhỏ thường xanh, đỏ hoặc tím.	\N	Vùng nhiệt đới và ôn đới ấm; đất canh tác, bãi trống và vườn rau.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Rau dền (Amaranthus) là chi cây thân thảo được trồng lấy lá hoặc hạt. Nhiều loài chịu nóng tốt; lá và hạt được sử dụng làm thực phẩm ở nhiều khu vực.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
duckweed	Duckweed — Bèo tấm	\N	\N	Phiến nổi nhỏ màu xanh lục; mặt dưới có thể xanh nhạt hoặc hơi tím.	\N	Nước ngọt trên nhiều châu lục; ao hồ, mương và vùng nước ít dòng chảy.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Bèo tấm là nhóm thực vật thủy sinh rất nhỏ, nổi trên mặt nước và sinh trưởng nhanh; chúng hấp thụ chất dinh dưỡng hòa tan trong nước.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
eucheuma	Eucheuma — Rong Eucheuma	\N	\N	Thân rong phân nhánh màu đỏ, nâu đỏ hoặc xanh lục tùy loài và môi trường.	\N	Vùng biển nhiệt đới Ấn Độ Dương–Thái Bình Dương; thường bám trên đá hoặc rạn san hô nông.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Eucheuma là chi rong biển đỏ sống ở vùng biển nhiệt đới. Một số loài được nuôi trồng thương mại để thu carrageenan, chất tạo gel dùng trong thực phẩm và công nghiệp.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
halodule	Halodule — Cỏ biển Halodule	\N	\N	Lá mảnh màu xanh lục, mọc từ thân rễ bò ở nền cát hoặc bùn biển.	\N	Vùng ven bờ nhiệt đới và cận nhiệt đới, thường trên nền cát hoặc bùn nông.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Halodule là chi cỏ biển có lá hẹp, mọc ở vùng biển nông nhiệt đới và cận nhiệt đới. Chúng tạo sinh cảnh cho động vật đáy và góp phần ổn định trầm tích.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
hibiscus	Hibiscus — Dâm bụt	\N	\N	Hoa lớn màu đỏ, hồng, vàng, cam hoặc trắng; nhị thường kéo dài ở giữa hoa.	\N	Chi Hibiscus chủ yếu phân bố ở vùng nhiệt đới và cận nhiệt đới; nhiều loài được trồng làm cảnh.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Dâm bụt (Hibiscus rosa-sinensis và các loài Hibiscus khác) là cây bụi nhiệt đới có hoa lớn, thường được trồng làm cảnh. Màu sắc và hình dạng hoa đa dạng theo loài và giống.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
hornwort	Hornwort — Rong đuôi chó (hornwort)	\N	\N	Thân và lá thường xanh lục; hình dạng thay đổi theo loài và điều kiện nước.	\N	Nếu chỉ Ceratophyllum, cây thủy sinh nước ngọt phân bố rộng; tên phổ thông có thể chỉ nhóm khác.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Hornwort là tên tiếng Anh có thể chỉ nhóm thực vật có hoa Ceratophyllum hoặc nhóm rêu sừng anthocerotophytes. Cần xác nhận mẫu và tên khoa học để viết mô tả chính xác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
ironwood	Ironwood — Cây gỗ cứng (ironwood)	\N	\N	Tán lá xanh; gỗ lõi thường rất cứng và màu nâu sẫm, thay đổi theo loài.	\N	Ironwood là tên thông dụng cho nhiều loài ở các lục địa khác nhau; cần tên khoa học để xác định vùng phân bố.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Ironwood là tên gọi phổ thông dùng cho nhiều loài cây gỗ rất cứng ở các họ thực vật khác nhau. Vì tên này không xác định một loài duy nhất, cần tên khoa học hoặc mẫu cây để xác định đặc điểm và phân bố.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
mackerel	Mackerel — Cá thu	\N	\N	Lưng xanh xám với vằn hoặc hoa văn sẫm; hông bạc và bụng sáng.	\N	Vùng biển ôn đới và nhiệt đới; nhiều loài di chuyển theo đàn ở tầng nước giữa và tầng mặt.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá thu là tên chung cho một số loài cá biển bơi nhanh, thường ăn cá nhỏ và sinh vật phù du. Chúng có giá trị lớn trong khai thác và chế biến thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
mangrove	Mangrove — Cây ngập mặn (nhóm thực vật)	\N	\N	Lá thường xanh bóng; vỏ và rễ nâu xám, hoa và quả tùy loài.	\N	Dọc bờ biển nhiệt đới và cận nhiệt đới ở vùng chịu ảnh hưởng thủy triều.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Mangrove chỉ các loài cây và bụi chịu mặn sống ở bờ biển nhiệt đới, đặc biệt tại cửa sông và bãi bùn; chúng giữ trầm tích và tạo nơi sống cho nhiều loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
microbat	Microbat — Dơi nhỏ (nhóm microbat)	\N	\N	Lông nâu, xám hoặc đen; màng cánh mỏng màu nâu sẫm hoặc đen.	\N	Các nhóm dơi nhỏ phân bố rộng toàn cầu; thường trú ở hang, hốc cây, mái nhà và săn mồi ban đêm.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Dơi nhỏ là cách gọi không chính thức cho các loài dơi kích thước nhỏ, phần lớn định vị bằng tiếng vang để tìm côn trùng. Phân loại dơi hiện đại không đơn giản chia thành microbat và megabat, nên cần loài cụ thể để định danh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
mud_crab	Mud crab — Cua bùn	\N	\N	Mai xanh ô-liu đến nâu sẫm; càng khỏe, màu xanh hoặc nâu đỏ.	\N	Vùng cửa sông, bãi bùn và rừng ngập mặn Ấn Độ Dương–Tây Thái Bình Dương.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cua bùn là nhóm cua lớn sống ở vùng bùn ven biển, cửa sông và rừng ngập mặn. Chúng ăn tạp, trú trong hang và được khai thác hoặc nuôi làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
pandanus	Pandanus — Dứa dại (Pandanus)	\N	\N	Lá dài xanh, mép có gai ở nhiều loài; một số có quả lớn màu cam hoặc đỏ.	\N	Các vùng nhiệt đới châu Á, châu Phi và Thái Bình Dương; ven biển, đầm lầy hoặc vườn.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Pandanus là chi cây nhiệt đới có lá dài, thường có mép gai và rễ chống ở một số loài. Chúng mọc ven biển, đầm lầy hoặc được trồng làm cảnh và lấy lá.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
pangolin	Pangolin — Tê tê	\N	\N	Vảy nâu vàng, nâu ô-liu hoặc nâu sẫm; bụng ít vảy và nhạt màu hơn.	\N	Các loài tê tê phân bố ở châu Phi và châu Á; rừng, đồng cỏ và cảnh quan nông nghiệp.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Tê tê là thú có vú phủ vảy keratin, dùng móng khỏe để phá tổ kiến và mối rồi bắt mồi bằng lưỡi dài. Nhiều loài đang bị đe dọa nghiêm trọng do săn bắt và buôn bán trái phép.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
seahorse	Seahorse — Cá ngựa	\N	\N	Màu vàng, nâu, cam, đỏ hoặc xanh; nhiều cá thể thay đổi màu để ngụy trang.	\N	Vùng biển nhiệt đới và ôn đới; thường sống trong cỏ biển, rừng ngập mặn và rạn san hô nông.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Cá ngựa là cá biển có đầu giống đầu ngựa, thân dựng đứng và đuôi có thể cuốn để bám vào thực vật. Ở nhóm này, cá đực mang trứng trong túi ấp.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
starfish	Starfish — Sao biển	\N	\N	Màu vàng, cam, đỏ, tím hoặc nâu tùy loài; bề mặt có thể có gai nhỏ hoặc u nổi.	\N	Đáy các đại dương, từ vùng triều đến biển sâu; rạn đá, cát hoặc rạn san hô.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Sao biển là động vật da gai sống ở đáy biển, thường có năm cánh nhưng số cánh thay đổi theo nhóm. Chúng ăn nhuyễn thể, sinh vật đáy hoặc chất hữu cơ tùy loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
stingray	Stingray — Cá đuối	\N	\N	Mặt lưng xám, nâu, đen hoặc đốm; mặt bụng thường trắng hoặc nhạt màu.	\N	Biển và một số hệ thống nước ngọt; thường nằm gần đáy trên cát hoặc bùn.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Cá đuối là nhóm cá sụn có thân dẹt, vây ngực mở rộng như cánh và thường sống gần đáy. Một số loài có gai ở đuôi có thể gây thương tích; đặc điểm và nguy cơ tùy loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sun_bear	Sun bear — Gấu chó	\N	\N	Lông đen ngắn và mảng sáng hình móng ngựa ở ngực; mõm thường màu nhạt.	\N	Rừng nhiệt đới Đông Nam Á; cần rừng có nguồn thức ăn và nơi trú ẩn.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Gấu chó (Helarctos malayanus) là loài gấu nhỏ sống ở các khu rừng nhiệt đới Đông Nam Á, có mảng lông sáng trên ngực và lưỡi dài. Chúng ăn quả, côn trùng, mật ong và các nguồn thức ăn khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
swiftlet	Swiftlet — Chim yến	\N	\N	Lông thường nâu sẫm hoặc đen xám, bụng nhạt hơn; cánh dài và hẹp.	\N	Nhiều loài phân bố ở Nam Á, Đông Nam Á và vùng nhiệt đới; làm tổ trong hang, vách đá hoặc công trình.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Chim yến là nhóm chim nhỏ bay nhanh, thường làm tổ ở hang, vách đá hoặc công trình phù hợp. Một số loài xây tổ chủ yếu bằng nước bọt và có tổ được thu hoạch làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
turmeric	Turmeric — Nghệ	\N	\N	Lá xanh lớn; thân rễ bên trong màu vàng cam đến cam đậm.	\N	Có nguồn gốc Nam Á; được trồng rộng ở vùng nhiệt đới ẩm, gồm Việt Nam.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Nghệ là cây thân thảo có thân rễ màu vàng cam, dùng làm gia vị, tạo màu và nguyên liệu trong một số sản phẩm truyền thống.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
aegiceras	Aegiceras — Aegiceras (cây ngập mặn)	\N	\N	Lá xanh bóng; hoa nhỏ màu trắng kem.	\N	Vùng ven biển nhiệt đới Ấn Độ Dương–Thái Bình Dương; bãi bùn và cửa sông.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Aegiceras là chi cây bụi hoặc cây gỗ nhỏ sống ở vùng ven biển nhiệt đới, thường xuất hiện trong sinh cảnh rừng ngập mặn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
aloe_vera	Aloe vera — Nha đam (lô hội)	\N	\N	Lá mọng xanh lục hoặc xanh xám, mép có gai nhỏ; gel bên trong trong suốt.	\N	Có nguồn gốc bán đảo Ả Rập; trồng ở vùng khô, nóng và đất thoát nước.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Nha đam là cây mọng nước có lá dày chứa gel trong; cây chịu hạn tốt và được dùng trong một số sản phẩm chăm sóc da, thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
avicennia	Avicennia — Cây mắm (Avicennia)	\N	\N	Lá xanh bóng; rễ thở mọc thẳng khỏi nền bùn.	\N	Bờ biển nhiệt đới và cận nhiệt đới; bãi bùn và cửa sông chịu mặn.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Avicennia là chi cây ngập mặn có rễ thở mọc nhô khỏi bùn. Chúng phát triển ở cửa sông và bờ biển nhiệt đới, chịu được môi trường nước lợ và đất thiếu oxy.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
bruguiera	Bruguiera — Cây vẹt (Bruguiera)	\N	\N	Lá xanh dày; hoa có thể xanh vàng hoặc đỏ nhạt; quả mầm dài ở một số loài.	\N	Rừng ngập mặn vùng Ấn Độ Dương–Tây Thái Bình Dương, thường trên bùn ổn định phía trong rừng.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Bruguiera là chi cây ngập mặn mọc ở bờ bùn và cửa sông nhiệt đới. Cây có rễ thích nghi với nền đất thiếu oxy và góp phần ổn định bờ biển.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
centipede	Centipede — Rết	\N	\N	Thân phân đốt màu vàng nâu, nâu đỏ hoặc đen; mỗi đốt có một đôi chân.	\N	Nhiều vùng trên thế giới; thường ẩn trong lá mục, đất, khe đá và nơi ẩm.	Có thể gây thương tích hoặc ngộ độc; không chạm hay tự bắt, giữ khoảng cách và liên hệ người có chuyên môn khi cần.	Rết là động vật chân khớp thân dài, mỗi đốt thân có một đôi chân. Chúng săn côn trùng và động vật không xương sống nhỏ; một số loài có nọc độc để hạ con mồi.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
cockroach	Cockroach — Gián	\N	\N	Thân dẹt màu nâu đỏ, nâu đen hoặc đen; nhiều loài có cánh phát triển.	\N	Phân bố gần như toàn cầu; ở lá mục, hốc cây, hang và nơi có thức ăn trong công trình.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Gián là nhóm côn trùng có thân dẹt, râu dài và thường hoạt động về đêm. Nhiều loài ăn tạp và phân giải chất hữu cơ; một số loài sống gần con người có thể gây ô nhiễm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
corbicula	Corbicula — Hến nước ngọt (Corbicula)	\N	\N	Vỏ thường tam giác tròn, màu vàng nâu đến nâu sẫm với vòng sinh trưởng.	\N	Sông, hồ và cửa sông ở nhiều châu lục; một số loài đã du nhập ngoài vùng bản địa.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Corbicula là chi trai hai mảnh vỏ sống ở nước ngọt hoặc nước lợ, thường vùi một phần trong cát hay bùn. Chúng lọc các hạt hữu cơ trong nước; một số loài có thể xâm lấn khi du nhập ra ngoài vùng bản địa.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
cymodocea	Cymodocea — Cỏ biển Cymodocea	\N	\N	Lá mảnh dạng dải màu xanh lục, mọc thành thảm dưới nước biển.	\N	Vùng biển nông nhiệt đới Ấn Độ Dương và Tây Thái Bình Dương.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Cymodocea là chi cỏ biển mọc thành thảm ở vùng biển nông; thảm cỏ ổn định nền đáy và tạo sinh cảnh cho nhiều động vật biển.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
dalbergia	Dalbergia — Chi cẩm lai (Dalbergia)	\N	\N	Lá xanh, thân gỗ nâu; gỗ lõi có màu nâu đỏ đến tím nâu tùy loài.	\N	Các vùng nhiệt đới và cận nhiệt đới châu Á, châu Phi và châu Mỹ; sinh cảnh tùy loài.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Dalbergia là chi cây gỗ thuộc họ Đậu, gồm nhiều loài có gỗ cứng và vân đẹp. Một số loài bị đe dọa bởi khai thác và buôn bán; tình trạng bảo tồn cần được xác định theo từng loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
dragonfly	Dragonfly — Chuồn chuồn	\N	\N	Thân có thể xanh, xanh lam, vàng, đỏ hoặc nâu; cánh trong suốt có gân rõ.	\N	Toàn cầu, thường gần ao, hồ, sông và đất ngập nước vì ấu trùng sống dưới nước.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Chuồn chuồn là côn trùng có mắt lớn và hai đôi cánh; ấu trùng sống dưới nước còn con trưởng thành bắt các côn trùng bay nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
earthworm	Earthworm — Giun đất	\N	\N	Thân phân đốt màu hồng nâu, đỏ nâu hoặc nâu tím, bề mặt ẩm.	\N	Đất ẩm giàu chất hữu cơ trên hầu hết châu lục; loài cụ thể có giới hạn riêng.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Giun đất sống trong đất ẩm, ăn chất hữu cơ đang phân hủy và đào đường hầm trong đất; hoạt động của chúng giúp làm tơi đất và tuần hoàn dinh dưỡng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
fruit_bat	Fruit bat — Dơi ăn quả	\N	\N	Lông nâu, xám hoặc đen; nhiều loài có mắt lớn và mõm dài.	\N	Vùng nhiệt đới và cận nhiệt đới châu Phi, châu Á và châu Đại Dương.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Dơi ăn quả là nhóm dơi dùng quả chín, mật hoa hoặc phấn hoa làm thức ăn; nhiều loài giúp phát tán hạt và thụ phấn cho cây rừng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
hairgrass	Hairgrass — Cỏ tóc thủy sinh	\N	\N	Lá mảnh dạng sợi màu xanh sáng đến xanh đậm, mọc thành cụm thấp.	\N	Tên gọi cho một số cây thủy sinh; vùng đất ẩm hoặc nước nông, còn tùy loài.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Hairgrass là tên thông dụng cho một số cây thủy sinh có lá mảnh như sợi tóc. Chúng thường tạo thảm thấp ở nền bể cá hoặc vùng nước nông khi có ánh sáng phù hợp.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
halophila	Halophila — Cỏ biển Halophila	\N	\N	Lá nhỏ màu xanh lục, mọc trên thân rễ bò dưới lớp cát hoặc bùn biển.	\N	Vùng biển nhiệt đới và cận nhiệt đới nông, trên nền cát hoặc bùn.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Halophila là chi cỏ biển có lá nhỏ, sống ở đáy biển nông và góp phần tạo nơi cư trú cho động vật thủy sinh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
honey_bee	Honey bee — Ong mật	\N	\N	Thân vàng nâu hoặc nâu đen với các khoang bụng; lông nhỏ mang phấn hoa.	\N	Phân bố rộng; làm tổ ở hốc cây, khe đá hoặc thùng nuôi, kiếm ăn trên cây hoa.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Ong mật sống thành đàn có tổ chức xã hội, thu mật hoa và phấn hoa để nuôi đàn. Chúng là loài thụ phấn quan trọng đối với nhiều cây trồng và thực vật hoang dã.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
hydrangea	Hydrangea — Cẩm tú cầu	\N	\N	Cụm hoa có thể xanh lam, hồng, tím hoặc trắng tùy giống và điều kiện đất.	\N	Nhiều loài có nguồn gốc châu Á và châu Mỹ; thường trồng ở nơi mát và ẩm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Cẩm tú cầu (Hydrangea) là chi cây bụi có cụm hoa lớn. Màu hoa ở một số loài thay đổi theo độ pH và thành phần nhôm trong đất; cây thường được trồng làm cảnh ở vùng khí hậu mát.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
jellyfish	Jellyfish — Sứa	\N	\N	Cơ thể thường trong mờ hoặc trắng xanh; một số loài hồng, vàng, tím hay ánh xanh.	\N	Các đại dương trên toàn thế giới, từ vùng ven bờ đến biển khơi; độ sâu tùy loài.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Sứa là tên chung cho nhiều động vật biển có cơ thể dạng chuông hoặc dù và thường có xúc tu. Chúng ăn sinh vật phù du hoặc con mồi nhỏ; một số loài có tế bào chích gây đau nên không nên chạm vào.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
millipede	Millipede — Cuốn chiếu	\N	\N	Thân nhiều đốt màu nâu, đen hoặc đỏ nâu; phần lớn đốt có hai đôi chân.	\N	Đất, lá mục và gỗ phân hủy ở nhiều vùng trên thế giới, đặc biệt nơi ẩm.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Cuốn chiếu là động vật chân khớp thân dài có nhiều đốt, thường ăn lá mục và chất hữu cơ trong đất, góp phần phân hủy vật chất thực vật.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
moss_rose	Moss rose — Hoa mười giờ	\N	\N	Lá mọng nhỏ màu xanh; hoa có thể hồng, đỏ, vàng, cam hoặc trắng.	\N	Có nguồn gốc Nam Mỹ; được trồng làm cảnh ở vùng nắng ấm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Moss rose là cây thân mọng thấp, ưa nắng và có hoa nhiều màu; ở Việt Nam tên gọi thường gặp là hoa mười giờ hoặc sam cảnh tùy giống.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
nipa_palm	Nipa palm — Dừa nước	\N	\N	Lá dài xanh đậm; quả mọc thành cụm lớn và chuyển nâu khi già.	\N	Vùng cửa sông và rừng ngập mặn Nam Á, Đông Nam Á và một phần Tây Thái Bình Dương.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Dừa nước là cây họ Cau sống ở bùn nước lợ và rừng ngập mặn, có thân rễ bò dưới đất và lá dài. Quả và lá được sử dụng trong đời sống địa phương.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
pine_tree	Pine tree — Cây thông	\N	\N	Lá hình kim xanh lục đến xanh xám; vỏ thân thường nâu xám và quả dạng nón.	\N	Chủ yếu ở Bắc bán cầu; rừng ôn đới, vùng núi và khu vực mát.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Thông là nhóm cây gỗ thường xanh có lá dạng kim và quả nón; nhiều loài sinh trưởng ở vùng khí hậu mát hoặc trên núi, được trồng lấy gỗ hoặc làm cảnh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
porcupine	Porcupine — Nhím	\N	\N	Lông nâu hoặc đen xen gai trắng đen; gai nổi bật dọc lưng và đuôi.	\N	Châu Á, châu Phi, châu Âu hoặc châu Mỹ tùy nhóm; rừng, hang và vùng đá.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Nhím là động vật gặm nhấm có lông biến đổi thành gai để tự vệ. Nhiều loài hoạt động về đêm, ăn vỏ cây, rễ, quả và các phần thực vật khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
red_algae	Red algae — Tảo đỏ	\N	\N	Màu từ đỏ hồng đến đỏ tím hoặc nâu đỏ tùy loài và độ sâu.	\N	Phần lớn sống ở biển trên toàn thế giới, bám đá hoặc nền cứng; một số nhóm sống ở nước ngọt.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Tảo đỏ thuộc ngành Rhodophyta, phần lớn sống ở biển nhưng một số loài sống trong nước ngọt. Chúng có sắc tố quang hợp đặc trưng; một số loài được dùng làm thực phẩm hoặc nguyên liệu tạo gel.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sargassum	Sargassum — Rong mơ	\N	\N	Rong màu vàng nâu đến nâu ô-liu, thường có nhánh và túi khí nhỏ.	\N	Vùng biển nhiệt đới và ôn đới ấm; nhiều loài bám đá ven bờ hoặc trôi nổi.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Sargassum là chi tảo nâu biển, nhiều loài có cấu trúc giống lá và túi khí giúp nổi. Chúng tạo sinh cảnh cho sinh vật biển; một số vùng có thể xuất hiện lượng tảo trôi dạt lớn theo mùa.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sika_deer	Sika deer — Hươu sao (sika)	\N	\N	Lông nâu đỏ với đốm trắng rõ ở nhiều cá thể mùa hè; bụng và mông nhạt hơn.	\N	Có nguồn gốc Đông Á; rừng, đồng cỏ ven rừng và một số khu vực đã được du nhập.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Nai sika (Cervus nippon) là loài hươu có nguồn gốc Đông Á, thường có đốm trắng trên lưng vào mùa hè. Chúng ăn cỏ, lá và chồi cây; đã được du nhập đến một số khu vực ngoài vùng bản địa.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
spirulina	Spirulina — Tảo xoắn (Spirulina)	\N	\N	Sinh khối màu xanh lam-lục do sắc tố quang hợp.	\N	Thường gắn với hồ kiềm và nước ấm; hiện được nuôi trong hệ thống nhân tạo ở nhiều vùng.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Spirulina là tên thường dùng cho vi khuẩn lam dạng sợi có màu xanh lam-lục, thường được nuôi trong nước kiềm. Chúng quang hợp và được sử dụng làm nguyên liệu thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
swamp_eel	Swamp eel — Lươn đồng	\N	\N	Da trơn màu nâu ô-liu hoặc nâu sẫm, bụng thường nhạt; vây khó thấy rõ.	\N	Nam Á và Đông Nam Á; ruộng, ao, đầm, mương và nền bùn nước ngọt.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Lươn đồng có thân dài, thường ẩn trong bùn ở ruộng, ao và mương nước ngọt. Chúng hoạt động chủ yếu vào ban đêm và ăn giun, côn trùng, cá nhỏ cùng các động vật khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
tabby_cat	Tabby cat — Mèo mướp	\N	\N	Lông có vân sọc, xoáy hoặc đốm; nền lông có thể xám, nâu, cam hoặc pha trắng.	\N	Mèo nhà được nuôi cùng con người trên toàn thế giới; mướp là kiểu hoa văn lông.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Tabby là kiểu hoa văn lông phổ biến ở mèo nhà, gồm các vằn, đốm hoặc đường xoáy; đây không phải một giống mèo riêng. Mèo nhà (Felis catus) là động vật ăn thịt nhỏ thường được nuôi làm bạn đồng hành.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
tea_plant	Tea plant — Cây chè	\N	\N	Lá xanh bóng, mép có răng cưa; hoa trắng kem với nhị vàng.	\N	Có nguồn gốc Đông Á; được trồng ở vùng đồi ẩm nhiệt đới và cận nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Chè (Camellia sinensis) là cây bụi thường xanh được trồng để thu hoạch búp và lá làm trà. Các phương pháp chế biến khác nhau tạo ra trà xanh, trà đen và những loại trà khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
thalassia	Thalassia — Cỏ biển Thalassia	\N	\N	Lá dài dạng dải màu xanh lục, thường mọc thành thảm dưới nước.	\N	Cỏ biển ở vùng biển nông nhiệt đới; chi tiết phân bố tùy loài Thalassia.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Thalassia là chi cỏ biển sống chìm ở vùng biển nông nhiệt đới. Các thảm cỏ biển cung cấp thức ăn, nơi trú ẩn và vùng sinh sản cho nhiều loài sinh vật biển.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
tree_frog	Tree frog — Ếch cây	\N	\N	Màu xanh, nâu hoặc xám giúp ngụy trang trên lá và vỏ cây; một số loài có vệt tương phản.	\N	Nhiều vùng nhiệt đới và ôn đới ấm; cây bụi, rừng và thảm thực vật gần nguồn nước.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Ếch cây là nhóm lưỡng cư thường leo trèo trên cành và lá; nhiều loài có đĩa bám ở đầu ngón chân. Chúng ăn côn trùng và thường sinh sản gần nước.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
white_eye	White eye — Chim vành khuyên	\N	\N	Lông thường xanh ô-liu, bụng nhạt và vòng lông trắng quanh mắt.	\N	Nhiều loài sống ở Nam Á, Đông Nam Á và đảo lân cận; thường ở rừng, vườn và bụi cây.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	White-eye là tên chung của các loài chim nhỏ thuộc họ Zosteropidae; nhiều loài có vòng lông trắng quanh mắt. Chúng thường kiếm ăn trên tán cây, ăn côn trùng nhỏ, mật hoa và quả tùy loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
wild_boar	Wild boar — Lợn rừng	\N	\N	Lông nâu sẫm hoặc đen; con non thường có sọc sáng dọc thân.	\N	Bản địa ở Âu-Á và Bắc Phi; rừng, đồng cỏ và vùng cây bụi.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Lợn rừng là thú có vú ăn tạp sống trong rừng và vùng cây bụi; chúng dùng mõm đào đất tìm rễ, củ, quả và động vật nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
wild_rice	Wild rice — Lúa hoang	\N	\N	Lá và thân xanh; bông, hạt thường xanh khi non rồi chuyển vàng nâu khi chín.	\N	Các loài Oryza mọc tự nhiên thường sống ở vùng đất ngập nước; phân bố khác nhau theo loài.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Lúa hoang là tên chung cho các loài Oryza mọc tự nhiên, gồm tổ tiên hoang dại của lúa trồng. Chúng thường sống ở vùng đất ngập nước và có vai trò trong nguồn gen phục vụ cải tiến giống lúa.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
atlas_moth	Atlas moth — Bướm Atlas	\N	\N	Cánh nâu đỏ đến nâu cam với mảng sáng, đường viền và hoa văn nổi bật.	\N	Nam Á và Đông Nam Á; sâu non sống trên cây chủ trong rừng nhiệt đới và vườn cây.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Bướm Atlas là loài bướm đêm lớn sống ở Nam và Đông Nam Á. Cánh có hoa văn nổi bật giống đầu rắn ở phần chóp; sâu non ăn lá của một số cây chủ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
bamboo_rat	Bamboo rat — Dúi	\N	\N	Lông nâu xám hoặc nâu sẫm, bụng nhạt; thân chắc, đầu to và răng cửa khỏe.	\N	Các loài dúi sống ở Nam Á và Đông Nam Á; đào hang trong đất ở rừng và bụi rậm.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Dúi là nhóm gặm nhấm sống trong hang, thường ăn rễ, thân, măng tre và các phần thực vật; một số loài được nuôi tại Việt Nam.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
cuttlefish	Cuttlefish — Mực nang	\N	\N	Da có thể trắng, nâu, đỏ hoặc đổi hoa văn nhanh nhờ tế bào sắc tố.	\N	Biển; thường gần đáy cát, bùn hoặc rạn, một số loài di chuyển theo mùa.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Mực nang là động vật thân mềm biển có thân bè, tám tay ngắn và hai xúc tu bắt mồi; chúng đổi màu để ngụy trang và săn cá, giáp xác nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
eleocharis	Eleocharis — Cỏ năng (Eleocharis)	\N	\N	Thân mảnh màu xanh, thường dạng trụ; cụm hoa nhỏ màu nâu ở đầu thân.	\N	Vùng ẩm và đất ngập nước trên nhiều châu lục; đầm lầy, ruộng và bờ ao.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Eleocharis là chi thực vật họ Cói, thường mọc ở đất ẩm, bờ ao và vùng đầm lầy. Nhiều loài có thân mảnh gần như không lá và đóng vai trò trong thảm thực vật vùng đất ngập nước.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
eucalyptus	Eucalyptus — Bạch đàn	\N	\N	Lá xanh xám hoặc xanh đậm, thường hẹp; vỏ cây trơn, xơ hoặc bong mảng tùy loài.	\N	Phần lớn có nguồn gốc Australia; nhiều loài được trồng ở vùng nhiệt đới và cận nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Bạch đàn là nhóm cây gỗ thường xanh, phần lớn có nguồn gốc Australia. Nhiều loài có tinh dầu trong lá và được trồng lấy gỗ, bột giấy hoặc làm cảnh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
gracilaria	Gracilaria — Rong câu (Gracilaria)	\N	\N	Thân rong đỏ, đỏ nâu hoặc đỏ lục, phân nhánh nhiều.	\N	Bờ biển nhiệt đới và ôn đới ấm; mọc tự nhiên hoặc được nuôi trồng.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Gracilaria là chi rong biển đỏ thường sống ở vùng ven biển. Một số loài được nuôi trồng làm nguyên liệu sản xuất agar, chất tạo gel dùng trong thực phẩm và phòng thí nghiệm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
grass_carp	Grass carp — Cá trắm cỏ	\N	\N	Vảy bạc xanh hoặc ô-liu, bụng sáng; thân dài với vảy tương đối lớn.	\N	Có nguồn gốc Đông Á; sống trong thủy vực nước ngọt và được nuôi ở nhiều nước.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá trắm cỏ là cá nước ngọt ăn thực vật, thường sống ở sông và hồ; chúng được nuôi lấy thịt và đôi khi dùng để kiểm soát thực vật thủy sinh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
grass_duck	Grass duck — Vịt cỏ	\N	\N	Lông thường nâu hoặc nâu loang; màu sắc thay đổi theo giống và giới tính.	\N	Giống vịt nội được nuôi tại Việt Nam, thường gắn với ruộng lúa, ao hồ và chăn nuôi nông hộ.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Grass duck không phải tên phổ thông chuẩn xác cho một loài duy nhất. Nếu dữ liệu muốn chỉ vịt nhà hoặc vịt sống ở đồng cỏ, cần xác nhận ảnh hoặc tên khoa học; không nên gán đặc điểm loài khi chưa định danh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
hog_badger	Hog badger — Lợn lửng	\N	\N	Lông xám nâu, mặt thường có vệt đen trắng; mõm dài và khỏe.	\N	Một số khu vực Nam Á và Đông Nam Á; rừng, vùng cây bụi và nơi có lớp lá mục.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Lợn lửng là thú có vú sống chủ yếu trên mặt đất, có mõm khỏe thích hợp đào bới và kiếm ăn trong lớp đất hoặc lá mục.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
king_cobra	King cobra — Rắn hổ mang chúa	\N	\N	Thân vàng ô-liu, nâu hoặc đen; một số cá thể có dải màu nhạt.	\N	Nam Á và Đông Nam Á; thường gắn với rừng, vùng cây bụi và khu vực gần nước.	Có thể gây thương tích hoặc ngộ độc; không chạm hay tự bắt, giữ khoảng cách và liên hệ người có chuyên môn khi cần.	Rắn hổ mang chúa (Ophiophagus hannah) là loài rắn độc lớn phân bố tại Nam Á và Đông Nam Á. Thức ăn chủ yếu của chúng là các loài rắn khác; đây là động vật hoang dã nguy hiểm cần được quan sát từ xa.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
kingfisher	Kingfisher — Chim bói cá	\N	\N	Nhiều loài có lưng xanh lam hoặc xanh lục ánh kim, bụng cam hoặc trắng và mỏ dài.	\N	Nhiều châu lục; thường sống ven sông, hồ, đầm lầy, cửa sông hoặc bờ biển.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Bói cá là nhóm chim săn mồi thường sống gần sông, hồ, đầm lầy hoặc bờ biển. Nhiều loài có mỏ dài và bắt cá bằng cách lao xuống nước; thức ăn và môi trường sống thay đổi theo loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
lemongrass	Lemongrass — Cây sả	\N	\N	Lá dài hẹp màu xanh, mép sắc; bẹ lá xanh nhạt và có mùi chanh.	\N	Được trồng phổ biến ở vùng nhiệt đới và cận nhiệt đới, thường trong vườn gia vị.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Sả là cây cỏ lâu năm có lá dài và mùi thơm của tinh dầu. Cây được dùng làm gia vị, nguyên liệu tạo hương và trồng phổ biến ở vùng nhiệt đới.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
mango_tree	Mango tree — Cây xoài	\N	\N	Lá xanh đậm, lá non có thể đỏ đồng; quả chín xanh, vàng, cam hoặc đỏ tùy giống.	\N	Có nguồn gốc Nam Á; được trồng rộng ở vùng nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Xoài (Mangifera indica) là cây ăn quả nhiệt đới thường xanh, cho quả thịt có vị từ chua đến ngọt tùy giống. Cây được trồng rộng rãi và quả được dùng tươi hoặc chế biến.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
moon_snail	Moon snail — Ốc mặt trăng	\N	\N	Vỏ tròn nhẵn màu kem, nâu hoặc xám, đôi khi có dải màu; chân mềm lớn.	\N	Nhiều vùng biển; thường vùi trong cát hoặc bùn vùng ven bờ.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Ốc mặt trăng là nhóm ốc biển có vỏ tròn, thường vùi mình trong cát. Nhiều loài là động vật săn mồi, có thể khoan vỏ và ăn các loài nhuyễn thể hai mảnh vỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
mouse_deer	Mouse deer — Cheo cheo	\N	\N	Lông nâu đỏ hoặc nâu vàng, bụng nhạt; thân nhỏ và chân mảnh.	\N	Rừng nhiệt đới Nam Á và Đông Nam Á, thường ẩn náu trong bụi cây rậm gần nước.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Cheo cheo là nhóm thú móng guốc nhỏ, sống kín đáo ở rừng nhiệt đới. Chúng thường kiếm ăn đơn độc, sử dụng lá, quả rụng và các phần thực vật mềm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
mudskipper	Mudskipper — Cá thòi lòi	\N	\N	Da xám nâu hoặc ô-liu, thường có đốm; vây ngực phát triển để chống đỡ khi bò trên bùn.	\N	Bãi bùn liên triều và rừng ngập mặn vùng Ấn Độ Dương–Tây Thái Bình Dương.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá thòi lòi sống ở bãi bùn ven biển và rừng ngập mặn. Chúng có thể di chuyển trên nền bùn khi thủy triều rút và giữ ẩm để trao đổi khí.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
pearl_weed	Pearl weed — Pearl weed (cây thủy sinh nhỏ)	\N	\N	Thân và lá nhỏ màu xanh tươi; cây thường tạo bụi hoặc thảm thấp.	\N	Tên phổ thông dùng cho một số cây thủy sinh nhỏ; cần tên khoa học để xác định vùng bản địa.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Pearl weed là tên thương mại được dùng cho một số cây thủy sinh nhỏ, thường được trồng trong bể để tạo thảm hoặc cụm lá thấp. Vì tên này không xác định một loài duy nhất, cần đối chiếu mẫu cây để khẳng định tên khoa học.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
ri_chicken	Ri chicken — Gà ri	\N	\N	Bộ lông thường vàng nâu hoặc nhiều màu; màu sắc thay đổi theo dòng gà và giới tính.	\N	Giống gà nội được nuôi tại Việt Nam, phổ biến trong hệ thống chăn nuôi hộ gia đình.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Gà Ri là giống gà bản địa Việt Nam, thường có vóc dáng nhỏ, khả năng kiếm ăn tốt và thích nghi với điều kiện chăn nuôi nông hộ. Màu lông và đặc điểm ngoại hình có thể thay đổi giữa các dòng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
rice_plant	Rice plant — Cây lúa	\N	\N	Lá xanh dài; bông lúa chuyển vàng khi hạt chín, hạt khác màu tùy giống.	\N	Được trồng toàn cầu ở vùng nhiệt đới và ôn đới ấm; ruộng ngập nước hoặc đất khô tùy giống.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Lúa là cây lương thực thuộc họ Hòa thảo, tạo hạt gạo là nguồn thực phẩm chính ở nhiều quốc gia. Cây thường được trồng ở ruộng ngập nước hoặc trên đất khô tùy giống.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sea_grapes	Sea grapes — Rong nho	\N	\N	Rong xanh với các nhánh nhỏ tròn như chùm nho.	\N	Vùng biển nhiệt đới Ấn Độ Dương–Thái Bình Dương; nước nông và nền đá hoặc san hô.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Rong nho là loại rong biển xanh có các nhánh nhỏ giống chùm nho; nó sống ở vùng biển ấm và được dùng làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sea_turtle	Sea turtle — Rùa biển	\N	\N	Mai xanh ô-liu, nâu hoặc nâu đỏ tùy loài; da và vây thường xám lục.	\N	Đại dương nhiệt đới và ôn đới; nhiều loài di cư xa giữa vùng kiếm ăn và bãi đẻ.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Rùa biển là nhóm bò sát thích nghi với đại dương, có chi dạng mái chèo; con cái lên bãi cát đẻ trứng và nhiều loài bị đe dọa bởi đánh bắt, rác nhựa, mất bãi đẻ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sea_urchin	Sea urchin — Nhím biển	\N	\N	Gai đen, tím, đỏ, xanh hoặc nâu; màu biến đổi đáng kể giữa các loài.	\N	Đáy đại dương; thường trên đá, rạn san hô, cỏ biển và nền cát.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Nhím biển là động vật da gai có cơ thể gần hình cầu phủ gai; chúng sống ở đáy biển và nhiều loài ăn tảo, ảnh hưởng đến thảm rong.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sonneratia	Sonneratia — Cây bần (Sonneratia)	\N	\N	Lá xanh dày; hoa thường có nhiều nhị trắng, hồng hoặc đỏ tùy loài.	\N	Cây ngập mặn ở Nam Á, Đông Nam Á và khu vực Ấn Độ Dương–Thái Bình Dương; bãi bùn và cửa sông.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Sonneratia là chi cây ngập mặn thường mọc ở cửa sông và bờ biển nhiệt đới. Một số loài có rễ thở nhô khỏi bùn, giúp trao đổi khí trong nền đất thiếu oxy.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
tailorbird	Tailorbird — Chim chích bông	\N	\N	Lưng xanh ô-liu, bụng nhạt; đầu hoặc trán có thể xanh lục hay nâu tùy loài.	\N	Nam Á và Đông Nam Á; vườn, bụi cây, hàng rào và rìa rừng.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Chích bông là nhóm chim nhỏ thường sống trong vườn và bụi cây. Một số loài kết hoặc khâu lá bằng sợi thực vật để tạo chiếc tổ nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
water_lily	Water lily — Hoa súng	\N	\N	Lá tròn xanh nổi trên nước; hoa thường trắng, hồng, tím hoặc vàng tùy loài.	\N	Nhiều vùng nhiệt đới và ôn đới; ao hồ, đầm và vùng nước ngọt chậm.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Súng là nhóm thực vật thủy sinh thuộc họ Nymphaeaceae, có lá nổi và hoa thường nổi trên mặt nước. Rễ và thân rễ bám trong bùn đáy ao hồ; khác với sen thuộc chi Nelumbo.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
weaver_ant	Weaver ant — Kiến dệt (kiến vàng)	\N	\N	Thân cam đỏ hoặc nâu đỏ, bụng có thể xanh nâu; chân dài và hàm khỏe.	\N	Vùng nhiệt đới châu Phi, châu Á và Australia; làm tổ trên cây bằng cách nối lá.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Kiến dệt tạo tổ bằng cách kéo lá lại gần nhau rồi nối chúng bằng tơ do ấu trùng tiết ra; chúng sống trên cây và săn côn trùng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
white_rose	White rose — Hoa hồng trắng	\N	\N	Cánh hoa trắng hoặc trắng kem; lá xanh và thân thường có gai tùy giống.	\N	Hoa hồng được trồng làm cảnh trên toàn thế giới trong vườn, nhà kính và trang trại hoa.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Hoa hồng trắng là dạng hoa hồng có cánh màu trắng, được trồng làm cảnh và dùng trong trang trí. Hình dáng, hương thơm và sức sinh trưởng tùy giống.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
woodpecker	Woodpecker — Chim gõ kiến	\N	\N	Lông thường đen trắng hoặc xanh lục tùy loài; nhiều loài có mảng đỏ trên đầu.	\N	Nhiều vùng rừng trên thế giới; thường tìm thức ăn trên thân và cành cây.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Chim gõ kiến thường bám thân cây và dùng mỏ gõ hoặc khoan vào gỗ để tìm côn trùng, đồng thời tạo hốc làm tổ. Nhiều loài có lưỡi dài và chân thích nghi để bám thân cây.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
apple_snail	Apple snail — Ốc bươu	\N	\N	Vỏ thường vàng nâu, nâu ô-liu hoặc có sọc; thân mềm màu xám đến vàng.	\N	Ốc bươu nước ngọt thường sống ở ao, hồ, mương và ruộng; nhóm này gồm loài bản địa lẫn loài du nhập.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Ốc táo là tên chung cho các loài ốc nước ngọt thuộc họ Ampullariidae. Chúng có mang và cơ quan hô hấp phụ ở nhiều loài; thức ăn gồm thực vật và vật chất hữu cơ, tùy loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
banana_tree	Banana tree — Cây chuối	\N	\N	Lá xanh lớn; bẹ lá xếp thành thân giả, quả thường vàng khi chín ở nhiều giống.	\N	Được trồng ở vùng nhiệt đới và cận nhiệt đới; vườn nhà, trang trại và nông trường.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Chuối là cây thân thảo lớn có lá rộng và buồng quả; nhiều giống được trồng ở vùng nhiệt đới để lấy quả ăn tươi, chế biến hoặc dùng lá trong nấu ăn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
banyan_tree	Banyan tree — Cây đa	\N	\N	Lá xanh bóng, vỏ xám nâu; quả sung nhỏ có thể chuyển đỏ tím khi chín.	\N	Nam Á và Đông Nam Á; rừng, làng quê, đền chùa và nơi được trồng làm bóng mát.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Cây đa là cây gỗ lớn có tán rộng; một số cành tạo rễ phụ buông xuống rồi phát triển thành thân chống. Cây tạo bóng mát và cung cấp nơi cư trú cho nhiều sinh vật.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
black_eagle	Black eagle — Đại bàng đen	\N	\N	Lông toàn thân chủ yếu đen hoặc nâu rất sẫm; mỏ và chân thường vàng nhạt.	\N	Nếu chỉ Ictinaetus malaiensis, phân bố ở Nam Á và Đông Nam Á; thường gắn với rừng.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Đại bàng đen (Ictinaetus malaiensis) là chim săn mồi sống trong rừng Nam và Đông Nam Á. Loài có cánh dài, bay lượn trên tán rừng và săn chim non, thú nhỏ hoặc trứng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
brown_algae	Brown algae — Tảo nâu	\N	\N	Màu vàng nâu, nâu ô-liu đến nâu sẫm do sắc tố đặc trưng.	\N	Chủ yếu ở biển; thường bám đá hoặc các bề mặt cứng từ vùng triều đến vùng sâu.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Tảo nâu là nhóm tảo chủ yếu sống ở biển, gồm nhiều dạng từ loài nhỏ đến rong lớn; chúng tạo thức ăn và nơi trú ẩn cho các sinh vật khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
coffee_tree	Coffee tree — Cây cà phê	\N	\N	Lá xanh bóng, hoa trắng thơm; quả chín đỏ hoặc vàng tùy giống.	\N	Các loài cà phê có nguồn gốc châu Phi; được trồng ở vùng nhiệt đới, từ vùng cao đến vùng thấp phù hợp.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Cà phê là cây bụi hoặc cây gỗ nhỏ thường xanh, cho quả mọng chứa hạt được rang để chế biến đồ uống; các giống có nhu cầu khí hậu khác nhau.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
common_carp	Common carp — Cá chép	\N	\N	Vảy vàng đồng, nâu ô-liu hoặc bạc; thân dày với râu ở khóe miệng.	\N	Có nguồn gốc Âu-Á, hiện được nuôi và du nhập rộng; ao, hồ và sông nước ngọt.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá chép (Cyprinus carpio) là cá nước ngọt ăn tạp, sống ở ao hồ, sông và các thủy vực khác. Loài được nuôi phổ biến làm thực phẩm và đã được du nhập ra nhiều khu vực.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
dung_beetle	Dung beetle — Bọ hung	\N	\N	Màu đen, nâu hoặc ánh kim xanh lục; nhiều loài có bề mặt cứng bóng.	\N	Đồng cỏ, rừng và nơi có phân động vật; phân bố rộng tùy loài.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Bọ hung là nhóm bọ cánh cứng có nhiều loài sử dụng phân động vật làm thức ăn hoặc nơi sinh sản, góp phần phân giải chất hữu cơ và cải thiện đất.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
field_mouse	Field mouse — Chuột đồng	\N	\N	Lông nâu xám hoặc nâu vàng, bụng nhạt; màu thay đổi theo loài và sinh cảnh.	\N	Tên này chỉ nhiều loài gặm nhấm ở đồng cỏ, ruộng và rìa rừng; cần tên khoa học để xác định chính xác.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Chuột đồng là tên gọi chung cho một số loài gặm nhấm sống ở đồng cỏ, ruộng và cảnh quan nông nghiệp. Chúng ăn hạt, cây non và đôi khi động vật không xương sống nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
green_algae	Green algae — Tảo lục	\N	\N	Màu xanh lục do diệp lục; hình thái từ tế bào đơn đến dạng sợi hoặc tản lớn.	\N	Biển, nước ngọt và môi trường ẩm trên toàn cầu; nhiều dạng bám đá hoặc nổi trong nước.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Tảo lục là nhóm sinh vật quang hợp có diệp lục, sống ở biển, nước ngọt hoặc nơi ẩm; chúng góp phần tạo oxy và là nguồn thức ăn trong hệ sinh thái thủy sinh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
longan_tree	Longan tree — Cây nhãn	\N	\N	Lá kép xanh đậm; quả chín vỏ nâu, cùi trắng trong và hạt đen.	\N	Được trồng rộng ở Đông Nam Á và các vùng nhiệt đới, cận nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Nhãn (Dimocarpus longan) là cây ăn quả nhiệt đới thuộc họ Bồ hòn. Quả chín có vỏ nâu, cùi trong ngọt bao quanh hạt lớn; cây được trồng phổ biến ở Đông Nam Á.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
lychee_tree	Lychee tree — Cây vải	\N	\N	Lá xanh bóng; quả chín thường có vỏ đỏ hồng và cùi trắng mọng nước.	\N	Có nguồn gốc Nam Trung Quốc và vùng lân cận; trồng ở vùng nhiệt đới và cận nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Vải (Litchi chinensis) là cây ăn quả nhiệt đới và cận nhiệt đới thuộc họ Bồ hòn. Quả có vỏ sần thường đỏ hoặc hồng khi chín, cùi trắng trong bao quanh hạt.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
mrigal_carp	Mrigal carp — Cá mrigal	\N	\N	Vảy bạc xám, lưng sẫm và bụng sáng; thân thuôn.	\N	Có nguồn gốc Nam Á; sống ở sông, hồ chứa và được nuôi trong ao.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá mrigal (Cirrhinus cirrhosus) là loài cá chép nước ngọt có nguồn gốc Nam Á, thường sống ở sông lớn và được nuôi làm thực phẩm trong các hệ thống nuôi ghép.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
night_heron	Night heron — Cò đêm	\N	\N	Lưng thường xám hoặc đen, bụng nhạt; đầu có thể đen với vùng trắng và mắt đỏ khi trưởng thành.	\N	Nhiều vùng trên thế giới; làm tổ ở cây gần nước, kiếm ăn ở đầm lầy, hồ và cửa sông.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Cò đêm là nhóm chim lội nước thuộc chi Nycticorax và các chi gần gũi, thường kiếm ăn lúc chạng vạng hoặc ban đêm. Chúng săn cá, ếch và động vật thủy sinh nhỏ ở vùng nước nông.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
orange_tree	Orange tree — Cây cam	\N	\N	Lá xanh bóng, hoa trắng thơm; quả chín thường màu cam hoặc vàng cam.	\N	Được trồng ở vùng nhiệt đới và cận nhiệt đới; nguồn gốc cam trồng phức tạp.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Cam là cây ăn quả có múi, cho quả mọng nước vị ngọt hoặc chua tùy giống; cây trồng phổ biến ở vùng nhiệt đới và cận nhiệt đới.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
papaya_tree	Papaya tree — Cây đu đủ	\N	\N	Lá xanh lớn xẻ sâu; quả xanh khi non và vàng cam hoặc vàng đỏ khi chín.	\N	Có nguồn gốc Trung Mỹ; được trồng rộng ở vùng nhiệt đới trong vườn và trang trại.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Đu đủ (Carica papaya) là cây thân mềm nhiệt đới, thường có thân đơn và lá lớn chia thùy ở ngọn. Quả chín có thịt màu vàng cam hoặc đỏ, được ăn tươi và chế biến.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
pomelo_tree	Pomelo tree — Cây bưởi	\N	\N	Lá xanh đậm, hoa trắng thơm; quả lớn có vỏ dày xanh hoặc vàng.	\N	Bưởi có nguồn gốc Đông Nam Á và vùng lân cận; trồng ở vùng nhiệt đới và cận nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Bưởi (Citrus maxima) là cây ăn quả có múi, cho quả lớn với vỏ dày và múi mọng nước. Cây được trồng rộng rãi ở vùng nhiệt đới và cận nhiệt đới.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
red_grouper	Red grouper — Cá mú đỏ	\N	\N	Thân đỏ cam hoặc nâu đỏ, có thể có đốm sẫm; bụng thường nhạt hơn.	\N	Cá mú biển thường sống gần đáy và gắn với rạn đá hoặc rạn san hô; phân bố tùy loài.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá mú đỏ là tên gọi cho một số loài cá mú có màu đỏ hoặc đỏ nâu, sống quanh rạn đá và rạn san hô. Chúng là cá săn mồi và có giá trị thương mại; cần tên khoa học để xác định chính xác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
rock_oyster	Rock oyster — Hàu đá	\N	\N	Vỏ xám, nâu hoặc trắng bẩn, thường gồ ghề; mặt trong sáng màu.	\N	Bám vào đá hoặc bề mặt cứng ở vùng triều và vùng biển ven bờ.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Hàu đá là nhóm nhuyễn thể hai mảnh vỏ bám vào đá hoặc nền cứng ở vùng ven biển. Chúng lọc các hạt thức ăn trong nước và thường sống thành cụm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
rove_beetle	Rove beetle — Bọ cánh ngắn	\N	\N	Thân thường đen hoặc nâu, đôi khi ánh kim; cánh cứng ngắn để lộ phần bụng.	\N	Đất ẩm, lá mục, bờ nước, phân động vật và các nơi có chất hữu cơ.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Bọ cánh ngắn là nhóm bọ cánh cứng có cánh cứng ngắn để lộ phần lớn bụng. Nhiều loài săn côn trùng nhỏ hoặc ăn chất hữu cơ trong đất và lá mục.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
rubber_tree	Rubber tree — Cây cao su	\N	\N	Lá xanh dạng kép ba lá chét; mủ cây màu trắng sữa.	\N	Có nguồn gốc lưu vực Amazon; trồng thương mại rộng ở vùng nhiệt đới ẩm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Cao su là cây gỗ nhiệt đới được trồng để khai thác mủ, nguyên liệu sản xuất cao su tự nhiên.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sambar_deer	Sambar deer — Nai	\N	\N	Lông nâu sẫm hoặc nâu xám; con đực có gạc phân nhánh.	\N	Nam Á và Đông Nam Á; rừng, vùng bụi rậm và khu vực gần nguồn nước.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Nai là loài hươu lớn sống trong rừng và khu vực gần nguồn nước ở Nam Á, Đông Nam Á; chúng ăn lá, chồi cây và thực vật khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
silver_carp	Silver carp — Cá mè trắng	\N	\N	Vảy bạc sáng, lưng xám xanh và bụng trắng; mắt nằm thấp trên đầu.	\N	Có nguồn gốc Đông Á, đặc biệt hệ thống sông Trung Quốc; được nuôi ở ao, hồ chứa và sông.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá mè trắng (Hypophthalmichthys molitrix) là cá nước ngọt ăn chủ yếu sinh vật phù du. Loài có nguồn gốc Đông Á và được nuôi tại nhiều nước để làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
syringodium	Syringodium — Cỏ biển Syringodium	\N	\N	Lá dạng sợi tròn, màu xanh lục, mọc thành thảm dưới nước biển.	\N	Cỏ biển vùng nước ven bờ nhiệt đới, thường trên nền cát hoặc bùn nông.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Syringodium là chi cỏ biển có lá hình trụ, mảnh như sợi, sống ở vùng biển nông ấm. Thảm cỏ biển tạo nơi cư trú cho sinh vật nhỏ và góp phần ổn định nền đáy.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
tokay_gecko	Tokay gecko — Tắc kè	\N	\N	Da xám xanh hoặc xanh ô-liu với các đốm cam đỏ và trắng.	\N	Nam Á và Đông Nam Á; cây, đá, vách nhà và khu vực có nhiều côn trùng.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Tắc kè là loài thằn lằn hoạt động về đêm, có tiếng kêu lớn và thường bám trên thân cây, vách đá hoặc tường để săn côn trùng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
vallisneria	Vallisneria — Cỏ lươn thủy sinh (Vallisneria)	\N	\N	Lá xanh dài dạng dải, mọc từ gốc và có thể vươn đến mặt nước.	\N	Cây thủy sinh nước ngọt phân bố ở nhiều vùng ôn đới và nhiệt đới; hồ, sông chậm và đầm.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Vallisneria là chi cây thủy sinh nước ngọt có lá dài dạng dải, mọc thành bụi từ thân rễ. Nhiều loài được trồng trong bể cá và hồ cảnh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
weeping_fig	Weeping fig — Cây si rủ	\N	\N	Lá xanh bóng, vỏ cây xám nhạt; quả nhỏ có thể đỏ tím khi chín.	\N	Nam Á, Đông Nam Á và Australia; được trồng làm cảnh ở vùng khí hậu ấm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Weeping fig là cây thân gỗ thường xanh có cành buông rủ và lá bóng; cây được trồng làm cảnh trong nhà hoặc ngoài trời ở vùng khí hậu ấm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
white_horse	White horse — Ngựa trắng	\N	\N	Lông trắng hoặc xám rất nhạt; da có thể hồng hoặc xám dưới lớp lông.	\N	Ngựa nhà được nuôi trên toàn thế giới ở đồng cỏ, trang trại và chuồng.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Ngựa trắng là ngựa có bộ lông trắng hoặc rất nhạt, không phải tên của một loài riêng. Ngựa nhà (Equus caballus) là thú móng guốc được con người thuần hóa để cưỡi, vận chuyển và làm việc.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
wild_rabbit	Wild rabbit — Thỏ hoang	\N	\N	Lông thường nâu xám, nâu vàng hoặc xám; bụng và đuôi thường sáng hơn.	\N	Thỏ hoang có vùng bản địa và vùng du nhập khác nhau; đồng cỏ, bụi cây và nơi có hang trú.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Thỏ hoang là tên chung cho các loài thỏ sống tự nhiên, có tai dài, chân sau khỏe và ăn thực vật. Chúng thường sinh sản nhanh và đóng vai trò con mồi quan trọng trong hệ sinh thái.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
banded_krait	Banded krait — Rắn cạp nia	\N	\N	Thân có khoang đen trắng hoặc đen vàng tương phản rõ rệt.	\N	Nam Á và Đông Nam Á; rừng, vùng nông nghiệp và nơi có con mồi, thường hoạt động ban đêm.	Có thể gây thương tích hoặc ngộ độc; không chạm hay tự bắt, giữ khoảng cách và liên hệ người có chuyên môn khi cần.	Rắn cạp nia (Bungarus fasciatus) có các khoang đen và vàng xen kẽ, phân bố ở nhiều khu vực Nam Á và Đông Nam Á. Loài thường hoạt động ban đêm và có nọc độc nguy hiểm; không nên tiếp cận hoặc bắt giữ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
barringtonia	Barringtonia — Chi chiếc (Barringtonia)	\N	\N	Lá xanh lớn; hoa ở một số loài có nhiều nhị dài trắng, hồng hoặc đỏ.	\N	Các loài phân bố ở châu Á nhiệt đới, Australia và đảo Thái Bình Dương; một số ở bờ sông hoặc biển.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Barringtonia là chi cây nhiệt đới gồm cây gỗ hoặc cây bụi; một số loài mọc ven sông và vùng ngập nước.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
blood_cockle	Blood cockle — Sò huyết	\N	\N	Vỏ gân nổi, màu trắng ngà đến nâu đỏ; mô mềm có sắc đỏ ở một số loài.	\N	Bãi bùn cát ven biển và cửa sông thuộc vùng Ấn Độ Dương–Tây Thái Bình Dương.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Sò huyết là nhuyễn thể hai mảnh vỏ sống vùi trong bùn cát vùng ven biển và cửa sông. Chúng lọc thức ăn từ nước và được khai thác làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
crepe_myrtle	Crepe myrtle — Tường vi (Lagerstroemia)	\N	\N	Lá xanh; cụm hoa hồng, tím, đỏ hoặc trắng tùy loài và giống.	\N	Có nguồn gốc chủ yếu ở Nam Á, Đông Nam Á và khu vực lân cận; được trồng làm cảnh ở vùng ấm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Tường vi (Lagerstroemia) là chi cây gỗ hoặc cây bụi thuộc họ Bằng lăng, thường được trồng làm cảnh nhờ các chùm hoa nổi bật. Nhiều loài có nguồn gốc ở châu Á và khu vực lân cận; đặc điểm cụ thể tùy loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
cryptocoryne	Cryptocoryne — Tiêu thảo thủy sinh (Cryptocoryne)	\N	\N	Lá xanh đến nâu đỏ; phiến lá có thể thuôn dài, gợn sóng hoặc có hoa văn.	\N	Nam Á và Đông Nam Á; thường mọc ở suối, sông nhỏ và vùng đất ngập theo mùa.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Cryptocoryne là chi thực vật thủy sinh chủ yếu có nguồn gốc ở Nam Á và Đông Nam Á. Lá mọc thành cụm từ gốc, thường sống ở suối, sông nhỏ hoặc đầm lầy; hình dạng lá thay đổi theo loài và môi trường.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
magpie_robin	Magpie robin — Chích chòe than	\N	\N	Lông đen trắng ở nhiều cá thể; con cái thường nâu xám và nhạt màu hơn.	\N	Nam Á và Đông Nam Á; vườn, khu dân cư, bụi cây và rìa rừng.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Chích chòe than là chim nhỏ có lông đen trắng và đuôi dài, thường sống ở vườn và khu dân cư; chúng ăn côn trùng và có tiếng hót đa dạng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
red_squirrel	Red squirrel — Sóc đỏ	\N	\N	Lông thường đỏ cam đến nâu đỏ ở lưng, bụng nhạt và đuôi xù.	\N	Tên này có thể chỉ nhiều loài; sóc đỏ Á-Âu sống trong rừng từ châu Âu đến một phần Bắc Á.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Red squirrel là tên gọi phổ thông có thể chỉ nhiều loài sóc có bộ lông đỏ hoặc nâu đỏ. Sóc thường ăn hạt, quả, chồi cây và nấm; phân bố và đặc điểm nhận dạng cần xác định theo loài cụ thể.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sea_cucumber	Sea cucumber — Hải sâm	\N	\N	Thân mềm hình trụ, màu nâu, đen, đỏ hoặc vàng; bề mặt có thể có gai nhỏ.	\N	Đáy biển từ vùng nông đến sâu; sống trên cát, bùn hoặc rạn.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Hải sâm là động vật da gai sống ở đáy biển, thường ăn trầm tích và các hạt hữu cơ. Chúng góp phần xử lý vật chất hữu cơ và tuần hoàn dinh dưỡng ở đáy biển.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
spotted_dove	Spotted dove — Cu gáy	\N	\N	Lông nâu xám, cổ có mảng đen chấm trắng; ngực thường hồng xám nhạt.	\N	Nam Á và Đông Nam Á; vườn, đồng ruộng, bìa rừng và khu dân cư.	Không bắt chim hoang dã hoặc phá tổ; hạn chế làm xáo trộn nơi kiếm ăn, làm tổ và sinh sản.	Cu gáy là loài chim thuộc họ Bồ câu, thường có các đốm đen viền trắng ở hai bên cổ và tiếng gù đặc trưng. Chúng ăn hạt và thường kiếm ăn trên mặt đất.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
sweet_potato	Sweet potato — Khoai lang	\N	\N	Lá xanh có thể nguyên hoặc xẻ thùy; vỏ củ và ruột có nhiều màu tùy giống.	\N	Có nguồn gốc Trung và Nam Mỹ; hiện trồng toàn cầu ở vùng nhiệt đới và cận nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Khoai lang là cây trồng thân bò tạo củ dự trữ giàu tinh bột; cây được trồng rộng rãi ở vùng nhiệt đới và cận nhiệt đới làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
water_mimosa	Water mimosa — Rau nhút	\N	\N	Lá kép nhỏ xanh lục, khép lại khi bị chạm; thân nổi có mô xốp.	\N	Nam Á và Đông Nam Á; ao, mương, ruộng ngập và vùng nước chậm.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Rau nhút (Neptunia oleracea) là cây thủy sinh hoặc bán thủy sinh có thân nổi, lá kép nhỏ và mô xốp giúp nổi trên mặt nước. Cây được trồng làm rau ở một số vùng nhiệt đới.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
bougainvillea	Bougainvillea — Hoa giấy	\N	\N	Lá xanh; lá bắc quanh hoa thật thường hồng, tím, đỏ, cam hoặc trắng.	\N	Có nguồn gốc Nam Mỹ; được trồng làm cảnh ở vùng nhiệt đới và cận nhiệt đới nhiều nắng.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Hoa giấy là cây bụi hoặc dây leo thân gỗ, nổi bật bởi các lá bắc nhiều màu bao quanh hoa thật nhỏ. Cây ưa nắng và thường được trồng làm cảnh ở vùng khí hậu ấm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
indian_almond	Indian almond — Cây bàng	\N	\N	Lá xanh lớn chuyển vàng, cam hoặc đỏ trước khi rụng; quả xanh chuyển đỏ nâu khi già.	\N	Vùng nhiệt đới châu Á và Australia; được trồng làm bóng mát ở ven biển và đô thị.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Bàng nhiệt đới (Terminalia catappa) là cây gỗ có tán rộng, lá lớn và quả chứa hạt. Cây thường được trồng làm bóng mát tại các vùng nhiệt đới ven biển.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
mountain_goat	Mountain goat — Dê núi	\N	\N	Nếu chỉ mountain goat Bắc Mỹ, lông trắng kem dày; sừng đen, ngắn và cong nhẹ.	\N	Nếu chỉ loài Bắc Mỹ, sống trên núi đá ở miền tây Bắc Mỹ; cần tên khoa học để xác nhận.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Mountain goat thường chỉ loài dê núi Bắc Mỹ, một thú móng guốc thích nghi với sườn núi đá và vách cao; cần tên khoa học nếu dữ liệu muốn chỉ loài khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
peach_blossom	Peach blossom — Hoa đào	\N	\N	Hoa thường hồng hoặc trắng; lá xanh và cành non có thể ánh đỏ nâu.	\N	Đào có nguồn gốc Trung Quốc và được trồng ở vùng ôn đới, cận nhiệt đới; tại Việt Nam phổ biến ở miền Bắc.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Đào (Prunus persica) là cây ăn quả rụng lá, có hoa hồng nhạt đến hồng đậm thường nở trước khi lá phát triển đầy đủ. Quả đào có thịt mềm và hạt cứng ở giữa.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
red_dragonfly	Red dragonfly — Chuồn chuồn đỏ	\N	\N	Thân đỏ hoặc đỏ cam ở nhiều loài; cánh trong suốt với gân rõ.	\N	Khu vực có ao, hồ, sông và đất ngập nước; phân bố chính xác tùy loài.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Chuồn chuồn đỏ là tên gọi thông dụng cho các loài chuồn chuồn có màu đỏ hoặc đỏ cam. Con trưởng thành thường săn muỗi và các côn trùng bay nhỏ gần vùng nước.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
water_buffalo	Water buffalo — Trâu nước	\N	\N	Da xám đen đến đen, lông thưa; sừng thường cong ra hai bên rồi hướng về sau.	\N	Động vật thuần hóa ở Nam Á và Đông Nam Á; được nuôi ở nhiều vùng nhiệt đới gần đồng cỏ và nguồn nước.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Trâu nước (Bubalus bubalis) là động vật móng guốc được thuần hóa ở châu Á, thích nghi với vùng nóng ẩm và thường ngâm mình trong nước hoặc bùn. Trâu được nuôi để lấy sức kéo, sữa và thịt.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
water_caltrop	Water caltrop — Củ ấu	\N	\N	Lá nổi xanh bóng; quả cứng nâu sẫm với các gai nhọn đặc trưng.	\N	Thực vật nước ngọt ở một số vùng châu Á và châu Âu; ao hồ, vùng nước chậm.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Cây ấu là thực vật thủy sinh có lá nổi và quả cứng có sừng; phần hạt bên trong được chế biến làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
water_spinach	Water spinach — Rau muống	\N	\N	Lá xanh hình mũi tên, thân xanh rỗng; một số giống có thân tím nhạt.	\N	Được trồng và phổ biến ở Nam Á, Đông Nam Á; ao, mương, ruộng ngập và vườn rau.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Rau muống là cây thân mềm mọc ở môi trường ẩm hoặc thủy sinh, có thân rỗng và lá hình mũi tên; đây là loại rau phổ biến ở Việt Nam.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
yellow_cattle	Yellow cattle — Bò vàng Việt Nam	\N	\N	Lông vàng đến vàng nâu; mõm và móng thường sẫm hơn, sừng thay đổi theo cá thể.	\N	Bò nội được nuôi ở nhiều vùng nông thôn Việt Nam, tại đồng cỏ và hệ thống chăn nuôi hộ gia đình.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Bò vàng là nhóm bò nội được nuôi phổ biến tại Việt Nam, có khả năng thích nghi với điều kiện chăn nuôi địa phương và khí hậu nhiệt đới.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
aedes_mosquito	Aedes mosquito — Muỗi Aedes (muỗi vằn)	\N	\N	Muỗi nhỏ màu đen hoặc nâu đen; một số loài có vằn trắng bạc trên chân và thân.	\N	Vùng nhiệt đới, cận nhiệt đới và một số vùng ôn đới; ấu trùng phát triển trong nước đọng.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Muỗi Aedes là nhóm muỗi thường có các vằn sáng trên thân hoặc chân. Muỗi cái hút máu để phát triển trứng; một số loài, gồm Aedes aegypti và Aedes albopictus, có thể truyền virus gây sốt xuất huyết.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
asian_elephant	Asian elephant — Voi châu Á	\N	\N	Da xám nâu, tai lớn; một số cá thể có đốm hồng nhạt ở mặt, tai và vòi.	\N	Quần thể còn lại rải rác ở Nam Á và Đông Nam Á, tại rừng và đồng cỏ có nước.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Voi châu Á là động vật có vú ăn cỏ lớn, có vòi dài và sống theo nhóm xã hội; chúng cần vùng sinh cảnh rộng và chịu sức ép từ mất môi trường sống.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
bengal_monitor	Bengal monitor — Kỳ đà Bengal	\N	\N	Vảy nâu xám hoặc vàng nâu với đốm sẫm; bụng thường sáng hơn lưng.	\N	Chủ yếu Nam Á; rừng thưa, đồng cỏ, đất nông nghiệp và khu vực gần người.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Kỳ đà Bengal là loài thằn lằn lớn sống ở Nam Á và khu vực lân cận; chúng săn côn trùng, động vật nhỏ và trứng ở nhiều kiểu sinh cảnh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
giant_salvinia	Giant salvinia — Bèo tai chuột khổng lồ	\N	\N	Lá nổi xanh lục phủ lông chống thấm nước; cây tạo thảm dày trên mặt nước.	\N	Có nguồn gốc Nam Mỹ; loài thủy sinh xâm lấn ở nhiều vùng nhiệt đới.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Giant salvinia (Salvinia molesta) là dương xỉ thủy sinh nổi có khả năng sinh trưởng rất nhanh. Khi phát triển dày đặc, cây che mặt nước, làm giảm ánh sáng và oxy trong thủy vực.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
jackfruit_tree	Jackfruit tree — Cây mít	\N	\N	Lá xanh bóng; quả vỏ xanh khi non và vàng lục hoặc nâu vàng khi chín.	\N	Có nguồn gốc Nam Á; trồng rộng khắp vùng nhiệt đới ẩm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Mít là cây gỗ nhiệt đới cho quả lớn với nhiều múi bao quanh hạt; quả chín có mùi thơm, còn quả non cũng được dùng trong món ăn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
rhesus_macaque	Rhesus macaque — Khỉ rhesus (khỉ vàng Ấn Độ)	\N	\N	Lông nâu xám, mặt và mông có da hồng đỏ; màu lông thay đổi theo quần thể.	\N	Có nguồn gốc Nam Á; hiện diện từ vùng núi đến đồng bằng và cảnh quan đô thị.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Khỉ rhesus là linh trưởng có nguồn gốc Nam Á, sống ở nhiều kiểu sinh cảnh và đôi khi gần khu dân cư. Chúng ăn tạp, sống theo đàn và có cấu trúc xã hội phức tạp.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
snakehead_fish	Snakehead fish — Cá lóc	\N	\N	Lưng nâu ô-liu hoặc đen xanh, có thể có vằn và đốm; bụng sáng hơn.	\N	Nước ngọt châu Á và một số vùng châu Phi tùy nhóm; ao, hồ, đầm lầy và sông chậm.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá lóc là cá nước ngọt có thân dài và miệng rộng, sống ở ao, kênh rạch và ruộng; chúng săn cá và các động vật thủy sinh nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
water_dropwort	Water dropwort — Rau cần nước	\N	\N	Lá xanh xẻ thùy; thân mềm thường xanh nhạt khi mọc trong nước.	\N	Ruộng ngập, mương, bờ ao và vùng đất ngập nước ở nhiều khu vực châu Á.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Rau cần nước là cây thân thảo ưa ẩm, mọc ở ruộng nước, bờ mương hoặc vùng đất ngập. Thân và lá non được dùng làm rau trong nhiều món ăn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
water_hyacinth	Water hyacinth — Bèo lục bình	\N	\N	Lá xanh bóng, cuống phình xốp; hoa tím nhạt đến tím xanh với phần giữa vàng nhạt.	\N	Có nguồn gốc Nam Mỹ; hiện lan rộng ở sông chậm, ao hồ và kênh rạch vùng nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Bèo tây (Eichhornia crassipes, còn gọi Pontederia crassipes) là cây thủy sinh nổi có cuống lá phình và hoa tím nhạt. Cây sinh trưởng nhanh, có thể phủ kín mặt nước và làm suy giảm oxy trong thủy vực.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
water_wisteria	Water wisteria — Thủy cúc (Water wisteria)	\N	\N	Lá xanh tươi, xẻ thùy sâu khi ngập nước; thân mềm và mọc nhanh.	\N	Có nguồn gốc Nam Á; vùng đầm lầy và thủy vực nước ngọt, cũng được trồng trong bể cá.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Water wisteria (Hygrophila difformis) là cây thủy sinh thuộc họ Ô rô, có nguồn gốc ở tiểu lục địa Ấn Độ. Lá thay đổi hình dạng tùy điều kiện mọc trên cạn hoặc ngập nước.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
yellowfin_tuna	Yellowfin tuna — Cá ngừ vây vàng	\N	\N	Lưng xanh ánh kim, hông bạc; vây lưng và vây hậu môn màu vàng.	\N	Vùng biển nhiệt đới và cận nhiệt đới toàn cầu, thường ở tầng nước mặt ngoài khơi.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá ngừ vây vàng là cá biển bơi nhanh, có vây lưng và vây hậu môn màu vàng nổi bật; loài này có giá trị lớn trong nghề cá.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
clouded_leopard	Clouded leopard — Báo gấm	\N	\N	Lông vàng xám hoặc nâu xám với các đốm lớn viền đen dạng đám mây.	\N	Một phần Nam Á và Đông Nam Á; gắn với các khu rừng nhiệt đới và cận nhiệt đới.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Báo gấm là loài mèo rừng có các đốm lớn dạng mây trên lông, thích nghi với môi trường rừng và có khả năng leo trèo tốt.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
flamboyant_tree	Flamboyant tree — Cây phượng vĩ	\N	\N	Hoa đỏ cam rực rỡ, lá kép nhỏ màu xanh và quả dài màu nâu khi già.	\N	Có nguồn gốc Madagascar; được trồng làm cây cảnh tại vùng nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Phượng vĩ (Delonix regia) là cây thân gỗ có tán rộng và hoa đỏ cam rực rỡ thường nở vào mùa nóng. Cây được trồng làm bóng mát và cảnh quan ở nhiều vùng nhiệt đới.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
forest_scorpion	Forest scorpion — Bọ cạp rừng	\N	\N	Màu nâu, nâu đỏ hoặc đen; kích thước và sắc độ thay đổi theo loài.	\N	Sinh cảnh rừng và vùng ẩm, nhất là khu vực nhiệt đới; thường ẩn dưới lá mục, đá hoặc gỗ mục.	Có thể gây thương tích hoặc ngộ độc; không chạm hay tự bắt, giữ khoảng cách và liên hệ người có chuyên môn khi cần.	Forest scorpion là tên gọi chung cho các loài bọ cạp sống trong rừng hoặc nơi ẩm. Chúng là động vật chân khớp săn mồi, thường ăn côn trùng và động vật không xương sống nhỏ; mức độ nguy hiểm tùy loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
freshwater_clam	Freshwater clam — Ngao/hến nước ngọt	\N	\N	Vỏ tròn hoặc bầu dục màu vàng nâu đến nâu đen; mặt trong có thể ánh trắng.	\N	Đáy sông, hồ và suối nước ngọt; cần họ hoặc loài cụ thể để xác định phân bố.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Nghêu hoặc clam nước ngọt là nhóm thân mềm hai mảnh vỏ sống ở đáy sông, hồ và suối. Chúng lọc các hạt trong nước; đặc điểm và vai trò sinh thái phụ thuộc vào loài.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
ground_squirrel	Ground squirrel — Sóc đất	\N	\N	Lông nâu xám hoặc nâu vàng, bụng nhạt; một số loài có sọc dọc thân.	\N	Các loài phân bố tùy nhóm ở châu Á, châu Âu, châu Phi hoặc châu Mỹ; đồng cỏ và vùng khô.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Sóc đất là nhóm gặm nhấm thường kiếm ăn trên mặt đất và đào hang để trú ẩn. Thức ăn có thể gồm hạt, quả, rễ cây và động vật nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
huntsman_spider	Huntsman spider — Nhện thợ săn	\N	\N	Màu nâu, xám hoặc nâu vàng, thường có hoa văn ngụy trang trên vỏ cây.	\N	Chủ yếu vùng nhiệt đới và cận nhiệt đới; dưới vỏ cây, khe đá và đôi khi trong nhà.	Có thể gây thương tích hoặc ngộ độc; không chạm hay tự bắt, giữ khoảng cách và liên hệ người có chuyên môn khi cần.	Nhện thợ săn thường có chân dài, thân dẹt và di chuyển nhanh. Chúng không dựa vào mạng bắt mồi để săn mà đuổi bắt côn trùng và động vật chân khớp nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
indigenuous_pig	Indigenuous pig — Lợn bản địa	\N	\N	Lông đen, đen trắng, nâu hoặc loang màu tùy giống.	\N	Các giống lợn bản địa được nuôi theo từng vùng; cần tên giống để xác định vùng cụ thể.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Lợn bản địa là cách gọi chung cho các giống lợn được nuôi lâu đời tại từng vùng. Kích thước, màu lông và khả năng thích nghi tùy giống địa phương.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
malabar_spinach	Malabar spinach — Rau mồng tơi	\N	\N	Lá xanh đậm, dày và mọng; thân có thể xanh hoặc tím đỏ.	\N	Có nguồn gốc vùng nhiệt đới châu Á; được trồng làm rau ở nơi ấm ẩm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Mồng tơi là cây dây leo nhiệt đới có lá dày, mọng nước và được trồng làm rau ăn lá; cây phát triển nhanh khi nóng ẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
man_pig_vietnam	Man pig vietnam — Lợn Mán	\N	\N	Lông thường đen, nâu hoặc có sọc sáng; hình thái thay đổi theo giống bản địa.	\N	Được nuôi tại một số vùng miền núi Việt Nam; phạm vi tùy giống địa phương.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Lợn Mán là cách gọi một số giống lợn bản địa miền núi Việt Nam. Chúng thường có vóc dáng nhỏ hơn lợn công nghiệp và thích nghi với hình thức chăn nuôi địa phương.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
rice_field_crab	Rice field crab — Cua đồng	\N	\N	Mai nâu xanh đến nâu tím; càng có thể sẫm màu hơn thân.	\N	Ruộng lúa, kênh mương, ao và các thủy vực nước ngọt; phạm vi tùy loài địa phương.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cua đồng sống ở ruộng lúa, mương và các thủy vực nước ngọt; chúng ăn tạp, đào hang ở bờ ruộng và là nguồn thực phẩm quen thuộc.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
rice_field_frog	Rice field frog — Ếch đồng	\N	\N	Da thường nâu, xanh ô-liu hoặc xám, có thể có sọc hay đốm ngụy trang.	\N	Ruộng lúa, ao nông, đầm và vùng đất ẩm ở Nam Á, Đông Nam Á tùy loài.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Ếch đồng là tên gọi chung cho các loài ếch sống ở ruộng lúa, ao và vùng đất ngập nước. Chúng ăn côn trùng cùng động vật không xương sống nhỏ và góp phần kiểm soát một số loài gây hại.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
star_gooseberry	Star gooseberry — Cây chùm ruột	\N	\N	Lá xanh nhỏ; quả có rãnh dọc, chuyển xanh nhạt hoặc vàng lục khi chín.	\N	Có nguồn gốc Nam Á, được trồng ở vùng nhiệt đới trong vườn nhà và vườn cây ăn quả.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Chùm ruột (Phyllanthus acidus), còn gọi star gooseberry, là cây nhỏ cho quả tròn có múi dọc và vị chua. Quả được dùng làm thực phẩm, ngâm hoặc chế biến thành gia vị ở một số vùng nhiệt đới.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
striped_dolphin	Striped dolphin — Cá heo sọc	\N	\N	Lưng xanh xám, bụng nhạt và các sọc tối chạy dọc hai bên thân.	\N	Biển nhiệt đới và ôn đới ấm trên toàn cầu, chủ yếu ngoài khơi.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Cá heo sọc (Stenella coeruleoalba) là thú biển có các sọc sẫm dọc hai bên thân. Loài thường sống theo nhóm ở vùng biển nhiệt đới và ôn đới ấm, ăn cá và mực.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
vietnamese_balm	Vietnamese balm — Kinh giới (Vietnamese balm)	\N	\N	Lá xanh có răng cưa, thân xanh hoặc hơi tím; cây có mùi thơm đặc trưng.	\N	Được trồng trong vườn rau Việt Nam; tên phổ thông cần đối chiếu với loài thực vật cụ thể.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Vietnamese balm là tên tiếng Anh có thể chỉ một số cây thơm được dùng làm rau gia vị. Cần xác nhận tên khoa học để tránh nhầm kinh giới với các loài cây gia vị gần gũi.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
walking_catfish	Walking catfish — Cá trê leo	\N	\N	Da nâu xám hoặc đen, không có vảy rõ; có nhiều râu quanh miệng.	\N	Nam Á và Đông Nam Á tùy loài; đầm lầy, ao, mương và vùng nước ít oxy.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Cá trê leo (Clarias batrachus và loài gần gũi) là cá nước ngọt có cơ quan hô hấp phụ, có thể di chuyển quãng ngắn trên nền ẩm. Chúng ăn tạp và thích nghi tốt với môi trường nước ít oxy.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
whiteleg_shrimp	Whiteleg shrimp — Tôm thẻ chân trắng	\N	\N	Thân bán trong suốt xanh xám hoặc trắng xanh; chân thường trắng nhạt.	\N	Có nguồn gốc bờ Thái Bình Dương châu Mỹ; hiện được nuôi rộng rãi ở vùng nhiệt đới.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Tôm thẻ chân trắng (Litopenaeus vannamei) là loài tôm biển có nguồn gốc Đông Thái Bình Dương, được nuôi rộng rãi vì sinh trưởng nhanh. Nuôi hiệu quả cần quản lý tốt chất lượng nước và dịch bệnh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
african_mahogany	African mahogany — Gụ châu Phi	\N	\N	Lá xanh đậm; gỗ lõi thường nâu đỏ đến nâu hồng tùy loài Khaya.	\N	Các loài Khaya bản địa vùng nhiệt đới châu Phi, gồm rừng ẩm và rừng bán rụng lá.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	African mahogany là tên thương mại của một số loài cây gỗ thuộc chi Khaya ở châu Phi. Gỗ được sử dụng trong đồ mộc và nội thất; cần tên khoa học để xác định loài cụ thể.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
asian_black_bear	Asian black bear — Gấu ngựa	\N	\N	Lông đen, ngực thường có mảng trắng hình chữ V hoặc lưỡi liềm.	\N	Nam Á và Đông Á; rừng ôn đới và cận nhiệt đới, từ vùng núi đến rừng thấp.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Gấu ngựa (Ursus thibetanus) là loài gấu châu Á có mảng lông sáng hình chữ V hoặc lưỡi liềm trên ngực. Chúng ăn tạp, leo trèo tốt và sống chủ yếu trong rừng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
asian_palm_civet	Asian palm civet — Cầy vòi hương	\N	\N	Lông xám nâu với đốm hoặc sọc sẫm trên thân; mõm dài và mặt có vệt tương phản.	\N	Nam Á và Đông Nam Á; rừng, vườn cây và cảnh quan có cây che phủ.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Cầy vòi hương là thú có vú hoạt động chủ yếu về đêm, có mõm dài và đuôi dài. Chúng ăn quả, côn trùng và động vật nhỏ, góp phần phát tán hạt trong rừng.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
dong_tao_chicken	Dong tao chicken — Gà Đông Tảo	\N	\N	Lông nhiều màu; chân rất to, thường đỏ hồng hoặc đỏ sẫm.	\N	Giống gà bản địa gắn với Đông Tảo, Hưng Yên, Việt Nam; hiện được nuôi ở nhiều nơi.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Gà Đông Tảo là giống gà bản địa Việt Nam nổi bật với đôi chân to và vảy chân dày; giống này được nuôi lấy thịt và có giá trị bảo tồn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
ninh_thuan_sheep	Ninh thuan sheep — Cừu Ninh Thuận	\N	\N	Lông thường trắng, kem hoặc nâu nhạt; một số cá thể có vùng đầu sẫm.	\N	Giống cừu được nuôi chủ yếu tại Ninh Thuận và vùng khô nóng lân cận ở Nam Trung Bộ.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Cừu Ninh Thuận là đàn cừu được chăn nuôi phổ biến tại vùng khô nóng ở Nam Trung Bộ Việt Nam. Chúng thích nghi với điều kiện chăn thả khô và được nuôi lấy thịt.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
red_shanked_douc	Red shanked douc — Voọc chà vá chân đỏ	\N	\N	Lông nhiều màu: mặt vàng cam, chân đỏ, cánh xám và vùng bụng nhạt.	\N	Một số khu rừng Trường Sơn thuộc Việt Nam, Lào và khu vực lân cận.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Voọc chà vá chân đỏ là linh trưởng sống trên cây trong các khu rừng Đông Dương, có bộ lông nhiều màu và chân đỏ nổi bật. Chúng chủ yếu ăn lá, quả và chồi non.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
softshell_turtle	Softshell turtle — Ba ba (rùa mai mềm)	\N	\N	Mai mềm màu nâu ô-liu hoặc xám, có thể có đốm; da thân xám nâu.	\N	Các loài rùa mai mềm sống ở sông, hồ và vùng nước ngọt hoặc lợ tại châu Phi, châu Á và Bắc Mỹ.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Ba ba là nhóm rùa nước ngọt có mai mềm và dẹt, cổ dài cùng mõm nhọn. Chúng sống ở sông, hồ hoặc ao và thường săn cá, giáp xác cùng động vật thủy sinh nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
water_fern_plant	Water fern plant — Dương xỉ nước	\N	\N	Tán lá xanh; hình thái lá thay đổi theo loài dương xỉ thủy sinh cụ thể.	\N	Vùng nhiệt đới hoặc ôn đới ẩm; thường ở ao, suối, bờ nước và vùng ngập.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Water fern là tên gọi có thể chỉ các nhóm dương xỉ thủy sinh như Azolla hoặc những chi sống trong môi trường nước. Kích thước, hình thái và cách sinh trưởng khác nhau giữa các nhóm nên cần tên khoa học để định danh chính xác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
yellow_burr_head	Yellow burr head — Yellow burr-head (cây thủy sinh)	\N	\N	Lá xanh dạng mũi tên hoặc thuôn; hoa nhỏ thường trắng và quả kết thành cụm.	\N	Tên phổ thông cho một số cây thủy sinh; thường ở nước nông hoặc bùn ẩm, cần tên khoa học để xác định.	Không thả cây hoặc sinh khối nuôi ra tự nhiên khi chưa rõ nguy cơ xâm lấn; chỉ thu hái ở vùng nước sạch.	Yellow burr-head là tên thông dụng cho một số cây thủy sinh thuộc nhóm họ Trạch tả; cần tên khoa học để xác nhận loài chính xác và tránh nhầm lẫn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
blue_swimmer_crab	Blue swimmer crab — Ghẹ xanh	\N	\N	Mai xanh lục hoặc xanh lam ở con đực; con cái thường ngả xanh nâu.	\N	Ấn Độ Dương và Tây Thái Bình Dương; vùng nước ven biển, cửa sông và nền đáy cát bùn.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Ghẹ xanh là loài cua biển có chân sau dẹt như mái chèo giúp bơi; chúng thường sống ở vùng ven biển và cửa sông.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
british_shorthair	British shorthair — Mèo Anh lông ngắn	\N	\N	Lông ngắn, dày; màu phổ biến xanh xám nhưng có nhiều màu và hoa văn khác.	\N	Giống mèo nhà được phát triển ở Vương quốc Anh, hiện được nuôi trên toàn thế giới.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	British Shorthair là giống mèo nhà có thân chắc, mặt tròn và bộ lông ngắn, dày. Màu lông có nhiều biến thể; giống này được nuôi làm thú đồng hành.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
fire_bellied_toad	Fire bellied toad — Cóc bụng lửa	\N	\N	Mặt lưng xanh đen hoặc nâu; bụng có mảng đỏ, cam hoặc vàng tương phản.	\N	Các loài cóc bụng lửa bản địa Đông Á và một phần châu Âu; thường sống ở vùng nước nông và nơi ẩm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Cóc bụng lửa là tên gọi cho một số loài cóc thuộc chi Bombina, có mặt bụng màu đỏ hoặc cam tương phản. Chúng sống gần nước và dùng màu sắc cảnh báo để báo hiệu chất tiết da không dễ chịu.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
freshwater_mussel	Freshwater mussel — Trai nước ngọt	\N	\N	Vỏ nâu, xanh ô-liu hoặc đen, thường có vòng tăng trưởng; mặt trong có thể ánh ngọc trai.	\N	Đáy sông, suối và hồ nước ngọt; phân bố cùng khả năng chịu ô nhiễm tùy loài.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Trai nước ngọt là nhóm thân mềm hai mảnh vỏ sống ở sông, suối và hồ. Chúng lọc các hạt lơ lửng trong nước; nhiều loài nhạy cảm với ô nhiễm và biến đổi dòng chảy.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
great_white_shark	Great white shark — Cá mập trắng lớn	\N	\N	Lưng xám xanh, bụng trắng với ranh giới màu rõ; thân hình thoi và vây lưng lớn.	\N	Nhiều vùng biển ôn đới và cận nhiệt đới trên thế giới, từ ven bờ đến ngoài khơi.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Cá mập trắng lớn là loài cá sụn săn mồi có kích thước lớn, phân bố ở nhiều vùng biển ôn đới và cận nhiệt đới. Chúng ăn cá, cá mập khác và động vật biển có vú.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
hmong_bobtail_dog	Hmong bobtail dog — Chó H’Mông cộc đuôi	\N	\N	Lông có thể đen, vàng, vện hoặc nhiều màu; đuôi ngắn tự nhiên tùy cá thể.	\N	Giống chó bản địa gắn với các cộng đồng vùng núi phía Bắc Việt Nam.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Chó H'Mông cộc đuôi là giống chó bản địa Việt Nam, thường có đuôi ngắn tự nhiên và thân hình chắc khỏe. Giống được biết đến với khả năng thích nghi và vai trò chó giữ nhà, hỗ trợ săn bắt truyền thống.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
indochinese_tiger	Indochinese tiger — Hổ Đông Dương	\N	\N	Lông vàng cam với sọc đen; bụng và mặt trong chân thường nhạt màu.	\N	Từng phân bố ở bán đảo Đông Dương; quần thể hoang dã hiện cực kỳ hiếm và phụ thuộc rừng được bảo vệ.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Hổ Đông Dương (Panthera tigris corbetti) là phân loài hổ từng phân bố ở Đông Nam Á lục địa. Loài cần vùng sinh cảnh rộng và nguồn con mồi dồi dào; mất sinh cảnh và săn bắt là các mối đe dọa lớn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
red_crowned_crane	Red crowned crane — Sếu đầu đỏ	\N	\N	Lông phần lớn trắng, cổ và cánh có mảng đen; đỉnh đầu có vùng da đỏ.	\N	Sinh sản ở Đông Bắc Á và di cư đến một số vùng đất ngập nước.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Sếu đầu đỏ là loài chim lớn gắn với các vùng đất ngập nước ở Đông Á. Chúng có mảng da đỏ trên đỉnh đầu và phụ thuộc vào nơi kiếm ăn, sinh sản được bảo vệ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
asian_painted_frog	Asian painted frog — Ếch vẽ châu Á	\N	\N	Da thường nâu hoặc nâu đỏ với mảng màu sáng và tối tương phản.	\N	Một số vùng Nam Á và Đông Nam Á; đất ẩm, lá mục và khu vực gần ao hoặc ruộng.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Ếch vẽ châu Á là loài lưỡng cư thân tròn, thường có màu sắc và hoa văn rõ. Chúng sống ở môi trường ẩm, ẩn dưới lá mục hoặc đất mềm và ăn động vật không xương sống nhỏ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
babylonia_areolata	Babylonia areolata — Ốc hương (Babylonia areolata)	\N	\N	Vỏ hình xoắn, nền kem hoặc vàng nhạt với các đốm nâu dạng lưới.	\N	Biển nhiệt đới Tây Thái Bình Dương; nền cát bùn ở vùng ven bờ.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Babylonia areolata là loài ốc biển có vỏ với các đốm và vệt nâu, sống trên nền cát bùn ở biển nông; loài được khai thác và nuôi làm thực phẩm.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
black_pepper_plant	Black pepper plant — Cây hồ tiêu	\N	\N	Lá xanh bóng dạng tim; chùm quả xanh khi non, chuyển đỏ khi chín.	\N	Có nguồn gốc Nam Á; được trồng ở các vùng nhiệt đới ẩm.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Hồ tiêu (Piper nigrum) là dây leo nhiệt đới cho các chùm quả nhỏ. Quả được thu hoạch và chế biến thành tiêu đen hoặc tiêu trắng, một gia vị phổ biến trong ẩm thực.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
black_tiger_shrimp	Black tiger shrimp — Tôm sú	\N	\N	Vỏ xám xanh đến nâu với các vằn ngang sẫm trên thân và đuôi.	\N	Ấn Độ Dương và Tây Thái Bình Dương; vùng biển ven bờ, cửa sông và nền đáy bùn cát.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Tôm sú là loài tôm biển có các vằn sẫm trên vỏ, được nuôi phổ biến trong ngành thủy sản ở nhiều nước nhiệt đới.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
elongated_tortoise	Elongated tortoise — Rùa núi vàng	\N	\N	Mai vàng nâu đến nâu sẫm, thuôn dài; đầu có thể vàng nhạt hoặc nâu.	\N	Nam Á và Đông Nam Á; rừng thường xanh, rừng thứ sinh và vùng cây bụi ẩm.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Rùa núi vàng (Indotestudo elongata) là loài rùa cạn có mai thuôn dài, sống trong rừng và vùng cây bụi tại Nam Á, Đông Nam Á. Loài này chịu sức ép từ mất sinh cảnh và buôn bán động vật hoang dã.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
golden_apple_snail	Golden apple snail — Ốc bươu vàng	\N	\N	Vỏ thường vàng nâu hoặc nâu ô-liu; thân mềm màu xám, vàng hoặc nâu.	\N	Có nguồn gốc Nam Mỹ, đã du nhập vào nhiều vùng nhiệt đới, gồm ruộng lúa Đông Nam Á.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Ốc bươu vàng thường chỉ các loài Pomacea, là ốc nước ngọt có vỏ lớn màu vàng nâu hoặc xanh ô-liu. Một số loài du nhập gây hại ruộng lúa và thực vật thủy sinh; cần phân biệt với các loài ốc bản địa.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
phu_quoc_ridgeback	Phu quoc ridgeback — Chó Phú Quốc	\N	\N	Lông thường vàng, đỏ, đen hoặc vện; nổi bật với dải lông mọc ngược dọc sống lưng.	\N	Giống chó bản địa gắn với đảo Phú Quốc, hiện được nuôi ở nhiều địa phương Việt Nam.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Chó Phú Quốc là giống chó bản địa Việt Nam, thường được nhận diện bởi dải lông mọc ngược trên lưng ở nhiều cá thể. Chúng có vóc dáng săn chắc và được nuôi làm chó đồng hành, giữ nhà.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
pig_tailed_macaque	Pig tailed macaque — Khỉ đuôi lợn	\N	\N	Lông nâu xám hoặc nâu vàng; mặt trần hồng nâu và đuôi tương đối ngắn.	\N	Nam Á và Đông Nam Á; rừng nhiệt đới, rừng thứ sinh và một số khu vực nông nghiệp lân cận.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Khỉ đuôi lợn (Macaca nemestrina và loài gần gũi) là linh trưởng sống ở rừng Đông Nam Á, có đuôi ngắn và mõm đặc trưng. Chúng ăn quả, hạt, lá và động vật nhỏ, đồng thời thường kiếm ăn trên mặt đất.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
reticulated_python	Reticulated python — Trăn gấm	\N	\N	Thân có hoa văn hình lưới nâu, vàng và đen; bụng thường nhạt màu.	\N	Nam Á và Đông Nam Á; rừng nhiệt đới, rừng thứ sinh, đầm lầy và vùng gần nước.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Trăn gấm là loài trăn lớn phân bố ở Nam Á và Đông Nam Á, có hoa văn dạng lưới trên thân. Chúng săn thú và chim, thường sống trong rừng, vùng đất thấp hoặc gần nguồn nước.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
beach_morning_glory	Beach morning glory — Muống biển	\N	\N	Lá xanh dày, thường hình thận; hoa hình phễu màu hồng tím hoặc hồng nhạt.	\N	Bãi cát và vùng ven biển nhiệt đới; thân bò lan giúp cố định cát.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Muống biển là cây bò lan chịu mặn, thường phát triển trên bãi cát ven biển và giúp giữ cát, ổn định nền đất.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
green_spiny_lobster	Green spiny lobster — Tôm hùm gai xanh	\N	\N	Vỏ xanh lục, xanh nâu hoặc xanh lam; râu dài và có gai.	\N	Tôm hùm gai sống ở rạn đá và rạn san hô vùng biển nhiệt đới; phân bố chính xác tùy loài.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Tôm hùm xanh gai là cách gọi phổ thông có thể chỉ một số loài tôm hùm gai thuộc chi Panulirus. Chúng sống ở rạn đá hoặc rạn san hô và hoạt động nhiều về đêm; cần tên khoa học để xác định loài chính xác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
white_cheeked_gibbon	White cheeked gibbon — Vượn má trắng	\N	\N	Lông đen hoặc kem tùy giới tính và loài; hai bên má có vùng lông trắng nổi bật.	\N	Các khu rừng Đông Nam Á; phụ thuộc rừng tán kín và hành lang rừng liên tục.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Vượn má trắng (Nomascus leucogenys hoặc loài gần gũi tùy định danh) là linh trưởng sống trên cây ở rừng Đông Nam Á. Chúng di chuyển bằng cách đu tay giữa các cành và thường sống theo nhóm gia đình; nhiều quần thể bị đe dọa.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
yellow_chrysanthemum	Yellow chrysanthemum — Hoa cúc vàng	\N	\N	Cụm hoa vàng với nhiều cánh; lá xanh xẻ thùy và thân có thể hơi có lông.	\N	Được trồng làm cảnh ở nhiều vùng; vườn, chậu và nhà lưới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Cúc vàng là nhóm hoa cúc có cụm hoa màu vàng, thường được trồng làm cảnh và dùng trong trang trí, lễ Tết. Hình dạng hoa và khả năng chịu thời tiết tùy giống.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
chinese_ferret_badger	Chinese ferret badger — Chồn bạc má Trung Hoa	\N	\N	Lông nâu xám với mảng sáng tối trên mặt; mõm thường nhạt màu.	\N	Một số vùng Đông Á và Đông Nam Á; rừng, vùng cây bụi và cảnh quan nông nghiệp lân cận.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Chồn bạc má Trung Hoa là thú ăn thịt nhỏ phân bố ở một số khu vực châu Á. Chúng thường hoạt động trên mặt đất và ăn côn trùng, giun, động vật nhỏ cùng các loại thức ăn khác.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
swallowtail_butterfly	Swallowtail butterfly — Bướm phượng	\N	\N	Cánh vàng, đen, xanh hoặc cam với hoa văn nổi bật; một số loài có đuôi cánh dài.	\N	Nhiều vùng trên thế giới; sâu non phụ thuộc vào cây chủ ở rừng, vườn và đồng cỏ.	Tránh tiếp xúc hoặc phá tổ khi không cần thiết; hạn chế thuốc trừ sâu không đúng hướng dẫn để bảo vệ sinh vật có ích.	Bướm phượng là nhóm bướm thường có cánh lớn, màu sắc nổi bật và phần đuôi kéo dài ở một số loài; sâu non ăn lá cây chủ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
vietnamese_native_dog	Vietnamese native dog — Chó ta (chó bản địa Việt Nam)	\N	\N	Màu lông đa dạng: vàng, đen, trắng, nâu hoặc loang; hình thái tùy quần thể.	\N	Chó nhà bản địa được nuôi rộng ở Việt Nam trong nông thôn, thị trấn và đô thị.	Nếu nuôi, cần bảo đảm chăm sóc, vệ sinh và kiểm tra thú y phù hợp; không thả vật nuôi vào khu bảo tồn.	Chó ta là cách gọi chung cho chó nhà được nuôi lâu đời tại Việt Nam. Ngoại hình, kích thước và tính khí khác nhau giữa các quần thể, không đại diện cho một giống thuần duy nhất.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
giant_freshwater_prawn	Giant freshwater prawn — Tôm càng xanh	\N	\N	Thân xanh xám đến nâu xanh; con đực thường có càng dài màu xanh.	\N	Sông và cửa sông ở Nam Á, Đông Nam Á và một phần khu vực Ấn Độ Dương–Thái Bình Dương.	Không thu hái hoặc sử dụng làm thực phẩm từ vùng nước ô nhiễm; tránh thả cá thể nuôi ra môi trường tự nhiên.	Tôm càng xanh (Macrobrachium rosenbergii) là loài giáp xác có giá trị nuôi trồng thủy sản ở vùng nhiệt đới. Con trưởng thành, đặc biệt là con đực, thường có đôi càng dài; ấu trùng cần môi trường nước lợ.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
large_antlered_muntjac	Large antlered muntjac — Mang lớn	\N	\N	Lông nâu đỏ đến nâu sẫm; con đực có gạc tương đối lớn.	\N	Được ghi nhận ở một số khu rừng Trường Sơn; sinh cảnh là rừng núi và vùng tán rừng kín.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Mang lớn là loài thú móng guốc hiếm được ghi nhận ở dãy Trường Sơn, có gạc lớn so với kích thước cơ thể; loài sống trong rừng và bị đe dọa bởi săn bắt, mất sinh cảnh.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
white_lipped_pit_viper	White lipped pit viper — Rắn lục mép trắng	\N	\N	Thường xanh lục với dải trắng hoặc vàng nhạt dọc mép môi; màu thay đổi theo cá thể.	\N	Nam Á và Đông Nam Á; rừng ẩm, bụi cây và rìa rừng, nhiều cá thể sống trên cây.	Có thể gây thương tích hoặc ngộ độc; không chạm hay tự bắt, giữ khoảng cách và liên hệ người có chuyên môn khi cần.	Rắn lục mép trắng (Trimeresurus albolabris, theo cách gọi phổ biến) là rắn lục có màu xanh và dải sáng dọc mép ở nhiều cá thể. Loài sống trên cây bụi và rừng ở Nam Á–Đông Nam Á; vết cắn cần được xử trí y tế khẩn cấp.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
yellow_apricot_blossom	Yellow apricot blossom — Hoa mai vàng	\N	\N	Hoa vàng tươi; lá xanh và thân gỗ màu nâu xám.	\N	Được trồng rộng ở miền Nam Việt Nam và các vùng khí hậu nhiệt đới ấm làm cây cảnh.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Hoa mai vàng thường gắn với cây mai (Ochna integerrima), loài cây bụi hoặc cây gỗ nhỏ được trồng làm cảnh ở Việt Nam. Hoa vàng nở rộ theo mùa, đặc biệt có ý nghĩa trong dịp Tết ở miền Nam.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
asian_small_clawed_otter	Asian small clawed otter — Rái cá vuốt bé châu Á	\N	\N	Lông nâu xám ở lưng; cằm và cổ thường nhạt màu, bàn chân có móng ngắn.	\N	Nam Á và Đông Nam Á; ven sông, hồ, đầm lầy và rừng ngập mặn.	Không săn bắt, cho ăn hoặc tiếp cận cá thể hoang dã; giữ khoảng cách và bảo vệ sinh cảnh tự nhiên.	Rái cá vuốt bé châu Á sống ở vùng đất ngập nước, sông và rừng ngập mặn; chúng dùng bàn chân linh hoạt để tìm động vật nhỏ làm thức ăn.	\N	2026-10-27 01:32:13.954998+07	2026-10-27 01:32:13.954998+07
acacia	Acacia — Cây keo (Acacia)	\N	\N	Lá hoặc phiến giả lá xanh xám; hoa nhiều loài màu vàng hoặc kem.	\N	Các loài keo có vùng bản địa khác nhau; nhiều loài được trồng ở vùng nhiệt đới và cận nhiệt đới.	Xác định đúng loài trước khi sử dụng; tuân thủ hướng dẫn an toàn khi trồng, thu hái và dùng hóa chất làm vườn.	Acacia là chi cây thuộc họ Đậu, gồm nhiều loài cây bụi và cây gỗ; một số loài được trồng lấy gỗ, nguyên liệu giấy hoặc phục hồi đất.	\N	2026-10-27 01:32:13.954998+07	2026-10-30 11:46:40.085466+07
grape	Grape — Cây nho (Vitis vinifera)	Vitis vinifera	Cây nho	Lá xanh có thùy răng cưa; quả mọng mọc thành chùm màu tím, đỏ rượu hoặc xanh lục.	Được trồng phổ biến ở vùng ôn đới, cận nhiệt đới và các vùng khô nắng.	Ninh Thuận, Bình Thuận và các vùng trồng cây ăn quả.	Rửa sạch quả trước khi ăn để loại bỏ dư lượng thuốc bảo vệ thực vật.	Cây nho (Vitis vinifera) là loài cây leo thân gỗ thuộc họ Nho (Vitaceae). Quả nho mọc thành chùm lớn với hai nhóm màu phổ biến là nho tím/đỏ và nho xanh, giàu chất chống oxy hóa polyphenol, resveratrol và vitamin C.	LC	2026-10-31 21:39:46.824931+07	2026-10-31 21:39:46.824931+07
\.


--
-- TOC entry 5555 (class 0 OID 25306)
-- Dependencies: 234
-- Data for Name: species_media; Type: TABLE DATA; Schema: biodiversity; Owner: postgres
--

COPY biodiversity.species_media (id, species_key, object_key, alt_text, photographer, license_name, created_at) FROM stdin;
27e28163-f454-4f21-87ce-d491be0a6cdf	acacia	species/acacia/a7f32e07153d4b788386d43ba9c7eb47.webp	\N	\N	\N	2026-10-30 11:46:40.560645+07
b66a7f10-6691-4e1f-a331-cfd20f81bd68	grape	species/grape.jpg	Grape — Cây nho (Vitis vinifera)	WildNote Field Capture	CC-BY-4.0	2026-10-31 21:39:46.824931+07
\.


--
-- TOC entry 5580 (class 0 OID 26021)
-- Dependencies: 259
-- Data for Name: species_proposals; Type: TABLE DATA; Schema: biodiversity; Owner: postgres
--

COPY biodiversity.species_proposals (id, proposed_by, suggested_species_key, common_name, scientific_name, description, habitat_description, distribution_description, status, reviewed_by, review_notes, reviewed_at, created_at, updated_at) FROM stdin;
\.


--
-- TOC entry 5575 (class 0 OID 25659)
-- Dependencies: 254
-- Data for Name: conversations; Type: TABLE DATA; Schema: chatbot; Owner: postgres
--

COPY chatbot.conversations (id, user_id, title, created_at, updated_at) FROM stdin;
827114d2-2b4f-42f1-85df-e8f0739c6997	32da1658-df3e-482e-98d9-5f6cd79f8834	Hoa học trò việt nam có màu gì	2026-10-31 21:15:56.078857+07	2026-10-31 21:15:59.308916+07
\.


--
-- TOC entry 5577 (class 0 OID 25690)
-- Dependencies: 256
-- Data for Name: message_feedback; Type: TABLE DATA; Schema: chatbot; Owner: postgres
--

COPY chatbot.message_feedback (id, message_id, user_id, rating, comment, created_at) FROM stdin;
\.


--
-- TOC entry 5576 (class 0 OID 25670)
-- Dependencies: 255
-- Data for Name: messages; Type: TABLE DATA; Schema: chatbot; Owner: postgres
--

COPY chatbot.messages (id, conversation_id, content, role, model_name, tokens_used, created_at) FROM stdin;
a1a833a2-e3e5-4561-ad21-2ee4d9e688de	827114d2-2b4f-42f1-85df-e8f0739c6997	Hoa học trò việt nam có màu gì	user	\N	\N	2026-10-31 21:15:56.078857+07
9d55aa01-223c-4eb0-89ac-c7c439bb9c76	827114d2-2b4f-42f1-85df-e8f0739c6997	**Hoa học trò** ở Việt Nam thường được hiểu là **hoa phượng vĩ** (cây phượng), loài gắn liền với tuổi học trò.\n\n**Đã xác nhận:** Hoa phượng có màu **đỏ cam rực rỡ** (đỏ thắm đến cam), nở rộ vào cuối xuân – đầu hè, đúng mùa thi.\n\n**Chưa chắc chắn:** Một số nơi cũng gọi "hoa học trò" là **hoa bằng lăng** (màu tím) hoặc **hoa me** (màu vàng), tùy vùng miền.\n\nNếu bạn muốn xác định loài hoa từ ảnh, hãy dùng tính năng **Scan** trong ứng dụng Wildnote nhé! 🌺	assistant	xiaomi/mimo-v2.6-flash	424	2026-10-31 21:15:59.308916+07
\.


--
-- TOC entry 5570 (class 0 OID 25582)
-- Dependencies: 249
-- Data for Name: badges; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.badges (id, code, name, description, icon_object_key, created_at) FROM stdin;
253657aa-d933-4700-8bd3-5d475478b58b	first_scan	First Scan	Complete your first AI species scan	\N	2026-10-31 17:49:37.561896+07
4a0cb36e-950b-40cb-8dc1-9b8a95eedab8	level_5	Explorer	Reach Level 5	\N	2026-10-31 17:49:37.561896+07
ab823ddb-9c2c-44ba-ba63-5764e36b9949	level_10	Naturalist	Reach Level 10	\N	2026-10-31 17:49:37.561896+07
f4277fc7-1f0d-4c55-b9fe-e7211a013c15	level_20	Conservationist	Reach Level 20	\N	2026-10-31 17:49:37.561896+07
\.


--
-- TOC entry 5574 (class 0 OID 25642)
-- Dependencies: 253
-- Data for Name: challenge_participants; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.challenge_participants (id, challenge_id, user_id, status, joined_at, completed_at) FROM stdin;
\.


--
-- TOC entry 5564 (class 0 OID 25479)
-- Dependencies: 243
-- Data for Name: comments; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.comments (id, post_id, author_user_id, parent_comment_id, body, created_at, updated_at, status, moderation_reason, moderated_by, moderated_at) FROM stdin;
\.


--
-- TOC entry 5573 (class 0 OID 25624)
-- Dependencies: 252
-- Data for Name: conservation_challenges; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.conservation_challenges (id, title, description, starts_at, ends_at, reward_xp, status, created_at, badge_code) FROM stdin;
\.


--
-- TOC entry 5579 (class 0 OID 25988)
-- Dependencies: 258
-- Data for Name: content_reports; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.content_reports (id, reporter_user_id, subject_type, subject_id, reason_code, details, status, assigned_to, resolution, resolved_at, created_at, updated_at) FROM stdin;
\.


--
-- TOC entry 5569 (class 0 OID 25566)
-- Dependencies: 248
-- Data for Name: event_participants; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.event_participants (id, event_id, user_id, participation_status, joined_at) FROM stdin;
\.


--
-- TOC entry 5568 (class 0 OID 25551)
-- Dependencies: 247
-- Data for Name: events; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.events (id, created_by_user_id, title, description, starts_at, ends_at, location_label, status, created_at) FROM stdin;
\.


--
-- TOC entry 5566 (class 0 OID 25520)
-- Dependencies: 245
-- Data for Name: field_journals; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.field_journals (id, owner_user_id, title, description, created_at, updated_at) FROM stdin;
\.


--
-- TOC entry 5567 (class 0 OID 25534)
-- Dependencies: 246
-- Data for Name: journal_entries; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.journal_entries (id, journal_id, observation_id, scan_id, species_key, entry_text, observed_at, created_at) FROM stdin;
\.


--
-- TOC entry 5585 (class 0 OID 33298)
-- Dependencies: 264
-- Data for Name: level_thresholds; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.level_thresholds (level, xp_required, badge_code) FROM stdin;
1	0	\N
2	50	\N
3	150	\N
4	300	\N
6	750	\N
7	1050	\N
8	1400	\N
9	1800	\N
11	2750	\N
12	3300	\N
13	3900	\N
14	4550	\N
15	5250	\N
16	6000	\N
17	6800	\N
18	7650	\N
19	8550	\N
21	10500	\N
22	11550	\N
23	12650	\N
24	13800	\N
25	15000	\N
26	16250	\N
27	17550	\N
28	18900	\N
29	20300	\N
30	21750	\N
31	23250	\N
32	24800	\N
33	26400	\N
34	28050	\N
35	29750	\N
36	31500	\N
37	33300	\N
38	35150	\N
39	37050	\N
40	39000	\N
41	41000	\N
42	43050	\N
43	45150	\N
44	47300	\N
45	49500	\N
46	51750	\N
47	54050	\N
48	56400	\N
49	58800	\N
50	61250	\N
5	500	level_5
10	2250	level_10
20	9500	level_20
\.


--
-- TOC entry 5563 (class 0 OID 25458)
-- Dependencies: 242
-- Data for Name: post_media; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.post_media (id, post_id, object_key, media_type, sort_order, created_at) FROM stdin;
75e44c03-8726-41a8-a355-dcea30451ccb	e93dfb38-2000-45d2-99e8-ddcb8be78f59	9aec877cb84f48babb0702b027b952d5.jpg	image	0	2026-10-31 21:14:25.671143+07
\.


--
-- TOC entry 5565 (class 0 OID 25504)
-- Dependencies: 244
-- Data for Name: post_reactions; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.post_reactions (id, post_id, user_id, reaction_type, created_at) FROM stdin;
\.


--
-- TOC entry 5562 (class 0 OID 25440)
-- Dependencies: 241
-- Data for Name: posts; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.posts (id, author_user_id, body, visibility, status, created_at, updated_at, moderation_reason, moderated_by, moderated_at) FROM stdin;
e93dfb38-2000-45d2-99e8-ddcb8be78f59	32da1658-df3e-482e-98d9-5f6cd79f8834	My fav color of water lily	public	active	2026-10-31 21:14:25.671143+07	2026-10-31 21:14:45.603082+07	\N	eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	2026-10-31 21:14:45.603082+07
\.


--
-- TOC entry 5583 (class 0 OID 26108)
-- Dependencies: 262
-- Data for Name: support_ticket_messages; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.support_ticket_messages (id, ticket_id, author_user_id, is_staff, body, created_at) FROM stdin;
\.


--
-- TOC entry 5582 (class 0 OID 26077)
-- Dependencies: 261
-- Data for Name: support_tickets; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.support_tickets (id, user_id, subject, message, category, status, assigned_to, created_at, updated_at) FROM stdin;
\.


--
-- TOC entry 5571 (class 0 OID 25597)
-- Dependencies: 250
-- Data for Name: user_badges; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.user_badges (id, badge_id, user_id, awarded_at) FROM stdin;
\.


--
-- TOC entry 5584 (class 0 OID 33285)
-- Dependencies: 263
-- Data for Name: user_xp; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.user_xp (user_id, total_xp, level, updated_at) FROM stdin;
eabe3c40-d12a-4e2b-bfa8-79b2f0022ef0	0	1	2026-10-31 17:49:37.561896+07
32da1658-df3e-482e-98d9-5f6cd79f8834	0	1	2026-10-31 21:11:52.232413+07
c63766c2-5fc4-4d11-873d-7e9d4622fcd5	0	1	2026-10-31 23:14:58.949824+07
\.


--
-- TOC entry 5572 (class 0 OID 25612)
-- Dependencies: 251
-- Data for Name: xp_transactions; Type: TABLE DATA; Schema: community; Owner: postgres
--

COPY community.xp_transactions (id, user_id, points, reason_code, source_type, source_id, created_at) FROM stdin;
\.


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


-- Completed on 2026-11-09 00:25:44

--
-- PostgreSQL database dump complete
--

\unrestrict A5y4klpRmGhihGxcZEifnAp2eVLwvtEkB04xr2ITSwRJRM5rgLjFpPcBybRbFLk

