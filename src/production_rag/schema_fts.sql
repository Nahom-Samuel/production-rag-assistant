DROP INDEX IF EXISTS chunks_bm25_idx;

CREATE INDEX IF NOT EXISTS chunks_search_vector_idx
    ON chunks USING GIN (search_vector)
    WHERE is_current = TRUE;
