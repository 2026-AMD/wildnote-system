-- =====================================================================
-- 03_xp_levels.sql — Bo sung he thong XP/Level cho Wildnote
-- (Anh Phuc chay thu cong tren DB wildnote — sau 01 va 02)
--
-- LUAT XP da chot (nhom 22/10):
--   +50 XP moi lan scan confirm species  (idempotent theo scan)
--   +50 XP moi lan save vao journal      (idempotent theo observation)
--   +reward_xp khi complete challenge    (co the kem badge)
--   Len level khi du XP; level cao thi XP yeu cau cang nhieu
--   -> cong thuc: can 50*n XP de tu level n len n+1
--      (L1->2: 50, L2->3: 100, L3->4: 150, ... ; tong tich luy tai L_n = 25*n*(n-1))
--   -> Level co badge_code se tu trao badge khi vuot qua
--
-- Tat ca deu idempotent (chay lai an toan).
-- =====================================================================

BEGIN;

-- 1) Bang tom tat XP/level moi user (cap nhat dong thoi voi ledger xp_transactions)
CREATE TABLE IF NOT EXISTS community.user_xp (
    user_id    UUID PRIMARY KEY,
    total_xp   INTEGER NOT NULL DEFAULT 0 CHECK (total_xp >= 0),
    level      INTEGER NOT NULL DEFAULT 1,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- 2) Bang nguong XP moi level (du lieu hoa — nhom sua/them level ma khong can doi code)
CREATE TABLE IF NOT EXISTS community.level_thresholds (
    level      INTEGER PRIMARY KEY,
    xp_required INTEGER NOT NULL,          -- XP TICH LUY de dat level nay
    badge_code VARCHAR(80)                 -- neu co -> tu trao badge khi len cap qua level nay
);

-- Seed level 1..50: xp_required = 25*n*(n-1)
INSERT INTO community.level_thresholds (level, xp_required)
SELECT n, 25 * n * (n - 1)
FROM generate_series(1, 50) AS n
ON CONFLICT (level) DO NOTHING;

-- 3) Chong trung lap XP: moi (user, loai nguon, nguon) chi duoc award 1 lan
CREATE UNIQUE INDEX IF NOT EXISTS ux_xp_transactions_dedupe
    ON community.xp_transactions (user_id, source_type, source_id)
    WHERE source_id IS NOT NULL;

-- 4) Chong trung badge: moi user chi co 1 badge moi loai
CREATE UNIQUE INDEX IF NOT EXISTS ux_user_badges_dedupe
    ON community.user_badges (user_id, badge_id);

-- 5) Challenge co the kem badge khi hoan thanh
ALTER TABLE community.conservation_challenges
    ADD COLUMN IF NOT EXISTS badge_code VARCHAR(80);

-- 6) Seed badge mau cho level (nhom co the sua ten/them badge)
INSERT INTO community.badges (code, name, description) VALUES
    ('level_5',  'Nha tham hiem',   'Dat cap 5'),
    ('level_10', 'Bao tang gia',    'Dat cap 10'),
    ('level_20', 'Vien hanh lam',   'Dat cap 20')
ON CONFLICT (code) DO NOTHING;

UPDATE community.level_thresholds SET badge_code = 'level_5'  WHERE level = 5;
UPDATE community.level_thresholds SET badge_code = 'level_10' WHERE level = 10;
UPDATE community.level_thresholds SET badge_code = 'level_20' WHERE level = 20;

COMMIT;
