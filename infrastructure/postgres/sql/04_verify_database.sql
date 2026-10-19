-- Wildnote v1.2 checks after running 01, 02, 03. Safe: read-only.
-- Run on the 'wildnote' database.
SELECT current_database() AS connected_database, current_user AS connected_user,
       current_setting('server_version') AS postgres_version;

-- Expected: ai_vision 3; auth 8; biodiversity 5; chatbot 3; community 13 (total 32).
SELECT table_schema AS service, COUNT(*) AS tables
FROM information_schema.tables
WHERE table_type = 'BASE TABLE'
  AND table_schema IN ('auth','ai_vision','biodiversity','community','chatbot')
GROUP BY table_schema ORDER BY table_schema;

-- Expected: 32 tables, 249 species, 4 roles, no stored prediction rank.
SELECT
  (SELECT COUNT(*) FROM information_schema.tables
   WHERE table_type = 'BASE TABLE'
     AND table_schema IN ('auth','ai_vision','biodiversity','community','chatbot')) AS total_tables,
  (SELECT COUNT(*) FROM biodiversity.species) AS species_count,
  (SELECT COUNT(*) FROM auth.roles) AS roles_count,
  (SELECT COUNT(*) FROM information_schema.columns
   WHERE table_schema = 'ai_vision' AND table_name = 'scan_predictions'
     AND column_name = 'rank') AS prediction_rank_columns;

-- Expected roles: customer / science_moderator / community_manager / super_admin.
SELECT code, name FROM auth.roles ORDER BY code;

-- Predicted results columns; should NOT include rank.
SELECT column_name, data_type
FROM information_schema.columns
WHERE table_schema = 'ai_vision' AND table_name = 'scan_predictions'
ORDER BY ordinal_position;

-- Expected: root community comment can have nullable parent_comment_id.
SELECT table_schema, table_name, column_name, is_nullable
FROM information_schema.columns
WHERE (table_schema = 'community' AND table_name = 'comments' AND column_name = 'parent_comment_id')
   OR (table_schema = 'chatbot' AND table_name = 'messages' AND column_name = 'role');
