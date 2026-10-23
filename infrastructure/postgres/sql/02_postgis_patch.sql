-- Wildnote patch v1.3: PostGIS + toa do loai + leaderboard view
-- Yeu cau chay SAU 01_create_schema_v1_2.sql (da co day du 32 bang).
-- Quyen: can CREATE EXTENSION (superuser hoac user duoc cap phep).
-- Nguoi duyet/duoc phep chay: Phuc (kiem soat database).
-- Khong thay doi bang cu; chi them cot/bang/view moi.

BEGIN;

-- 1. PostGIS extension
CREATE EXTENSION IF NOT EXISTS postgis;

-- 2. Cot bo sung cho species (tu Wikipedia / GBIF, bo sung boi enrichment script)
ALTER TABLE biodiversity.species
    ADD COLUMN IF NOT EXISTS wikipedia_summary TEXT,
    ADD COLUMN IF NOT EXISTS gbif_usage_key BIGINT;

CREATE INDEX IF NOT EXISTS idx_species_gbif_usage_key
    ON biodiversity.species (gbif_usage_key);

-- 3. Bang toa do loai sinh vat (nguon: GBIF, sau nay co the bo sung Mapblox)
CREATE TABLE IF NOT EXISTS biodiversity.species_occurrences (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY NOT NULL,
    species_key VARCHAR(120) NOT NULL,
    source VARCHAR(30) NOT NULL DEFAULT 'gbif',
    locality TEXT,
    country_code VARCHAR(2),
    latitude NUMERIC(9,6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude NUMERIC(9,6) NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    geom GEOGRAPHY(Point, 4326) NOT NULL,
    observed_on DATE,
    source_url TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    FOREIGN KEY (species_key) REFERENCES biodiversity.species(species_key)
);

CREATE INDEX IF NOT EXISTS idx_species_occurrences_species_key
    ON biodiversity.species_occurrences (species_key);

-- Tranh trung lap toa do cung loai/nguon khi chay enrichment nhieu lan
CREATE UNIQUE INDEX IF NOT EXISTS uq_species_occurrences_dedupe
    ON biodiversity.species_occurrences (species_key, source, latitude, longitude);

CREATE INDEX IF NOT EXISTS idx_species_occurrences_geom
    ON biodiversity.species_occurrences USING GIST (geom);

-- 4. Observations: bo sung GEOGRAPHY, backfill du lieu cu, dong bo tu trigger
ALTER TABLE biodiversity.observations
    ADD COLUMN IF NOT EXISTS geom GEOGRAPHY(Point, 4326);

UPDATE biodiversity.observations
SET geom = ST_SetSRID(
        ST_MakePoint(longitude::double precision, latitude::double precision),
        4326
    )::geography
WHERE geom IS NULL
  AND latitude IS NOT NULL
  AND longitude IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_observations_geom
    ON biodiversity.observations USING GIST (geom);

-- Trigger giu geom dong bo moi khi them/sua lat/lng (nguon van la 2 cot cu)
CREATE OR REPLACE FUNCTION biodiversity.fn_observations_sync_geom()
RETURNS trigger AS $$
BEGIN
    NEW.geom := ST_SetSRID(
        ST_MakePoint(NEW.longitude::double precision, NEW.latitude::double precision),
        4326
    )::geography;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_observations_sync_geom ON biodiversity.observations;
CREATE TRIGGER trg_observations_sync_geom
    BEFORE INSERT OR UPDATE OF latitude, longitude
    ON biodiversity.observations
    FOR EACH ROW
    EXECUTE FUNCTION biodiversity.fn_observations_sync_geom();

-- 5. View Top-10 diem so (man Leaderboard) - chi DOC, tong xp tu xp_transactions.
-- Luu y: view join doc schema auth (khong co FK xuyen schema, dung nhu quy tac v1.2).
CREATE OR REPLACE VIEW community.v_leaderboard_top AS
SELECT
    t.user_id,
    COALESCE(u.display_name, 'Unknown') AS display_name,
    COALESCE(SUM(t.points), 0)::INTEGER AS total_xp,
    DENSE_RANK() OVER (
        ORDER BY COALESCE(SUM(t.points), 0) DESC, t.user_id ASC
    ) AS rank
FROM community.xp_transactions t
LEFT JOIN auth.users u ON u.id = t.user_id
GROUP BY t.user_id, u.display_name;

COMMIT;

-- Cach kiem tra sau khi chay:
--   SELECT extname FROM pg_extension WHERE extname='postgis';
--   SELECT * FROM community.v_leaderboard_top LIMIT 3;
--   SELECT postgis_version();
