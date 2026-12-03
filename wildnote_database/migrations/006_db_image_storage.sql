-- Store binary image data directly in PostgreSQL across all media tables
ALTER TABLE community.post_media
    ADD COLUMN IF NOT EXISTS image_data BYTEA,
    ADD COLUMN IF NOT EXISTS mime_type VARCHAR(64);

ALTER TABLE biodiversity.species_media
    ADD COLUMN IF NOT EXISTS image_data BYTEA,
    ADD COLUMN IF NOT EXISTS mime_type VARCHAR(64);

ALTER TABLE biodiversity.species_proposals
    ADD COLUMN IF NOT EXISTS image_object_key TEXT,
    ADD COLUMN IF NOT EXISTS image_data BYTEA,
    ADD COLUMN IF NOT EXISTS image_mime_type VARCHAR(64);

ALTER TABLE biodiversity.observation_media
    ADD COLUMN IF NOT EXISTS image_data BYTEA,
    ADD COLUMN IF NOT EXISTS mime_type VARCHAR(64);

ALTER TABLE ai_vision.scans
    ADD COLUMN IF NOT EXISTS image_data BYTEA,
    ADD COLUMN IF NOT EXISTS image_mime_type VARCHAR(64);
