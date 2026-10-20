-- Simple post-deploy checks; run against database wildnote.
SELECT table_schema, COUNT(*) AS num_tables
FROM information_schema.tables
WHERE table_schema IN ('auth','ai_vision','biodiversity','community','chatbot') AND table_type='BASE TABLE'
GROUP BY table_schema ORDER BY table_schema;
-- Expected: 8 auth, 3 ai_vision, 5 biodiversity, 13 community, 3 chatbot.
SELECT column_name FROM information_schema.columns
WHERE table_schema='ai_vision' AND table_name='scan_predictions' ORDER BY ordinal_position;
-- Expected: id, scan_id, species_key, similarity_score, model_version, created_at (NO rank).
SELECT column_name, is_nullable FROM information_schema.columns
WHERE (table_schema='chatbot' AND table_name='messages' AND column_name='role')
   OR (table_schema='community' AND table_name='comments' AND column_name='parent_comment_id');
