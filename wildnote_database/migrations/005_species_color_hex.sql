-- 005_species_color_hex.sql
-- Adds the shared app display color swatch (color_hex) to biodiversity.species.
-- Safe and idempotent to run multiple times.

ALTER TABLE biodiversity.species
    ADD COLUMN IF NOT EXISTS color_hex VARCHAR(7);

ALTER TABLE biodiversity.species
    DROP CONSTRAINT IF EXISTS chk_species_color_hex;

ALTER TABLE biodiversity.species
    ADD CONSTRAINT chk_species_color_hex
    CHECK (color_hex IS NULL OR color_hex ~ '^#[0-9A-Fa-f]{6}$');
