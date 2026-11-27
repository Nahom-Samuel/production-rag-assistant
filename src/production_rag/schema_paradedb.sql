CREATE EXTENSION IF NOT EXISTS pg_search;

DROP INDEX IF EXISTS chunks_search_vector_idx;

DO $$
DECLARE
    existing_index_definition TEXT;
BEGIN
    SELECT indexdef
    INTO existing_index_definition
    FROM pg_indexes
    WHERE schemaname = current_schema()
      AND indexname = 'chunks_bm25_idx';

    IF existing_index_definition IS NOT NULL
       AND existing_index_definition NOT ILIKE '%is_current%' THEN
        DROP INDEX chunks_bm25_idx;
    END IF;
END
$$;

CREATE INDEX IF NOT EXISTS chunks_bm25_idx
    ON chunks USING bm25 (
        chunk_id,
        search_text,
        (access_role::pdb.literal),
        is_current
    );
