CREATE EXTENSION IF NOT EXISTS pg_search;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
    document_id TEXT PRIMARY KEY,
    corpus TEXT NOT NULL CHECK (corpus IN ('manual', 'ticket', 'staff_runbook')),
    source_uri TEXT NOT NULL,
    source_group_id TEXT,
    title TEXT NOT NULL,
    source_text TEXT NOT NULL,
    source_sha256 TEXT NOT NULL,
    corpus_version TEXT NOT NULL,
    chunker_config_hash TEXT NOT NULL,
    access_role TEXT NOT NULL CHECK (access_role IN ('public', 'staff')),
    indexed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (document_id, corpus_version)
);

CREATE TABLE IF NOT EXISTS document_versions (
    document_id TEXT NOT NULL REFERENCES documents (document_id) ON DELETE CASCADE,
    corpus_version TEXT NOT NULL,
    source_text TEXT NOT NULL,
    source_sha256 TEXT NOT NULL,
    chunker_config_hash TEXT NOT NULL,
    access_role TEXT NOT NULL CHECK (access_role IN ('public', 'staff')),
    indexed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (document_id, corpus_version),
    UNIQUE (document_id, corpus_version, access_role)
);

INSERT INTO document_versions (
    document_id, corpus_version, source_text, source_sha256,
    chunker_config_hash, access_role
)
SELECT
    document_id, corpus_version, source_text, source_sha256,
    chunker_config_hash, access_role
FROM documents
ON CONFLICT (document_id, corpus_version) DO NOTHING;

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL,
    corpus_version TEXT NOT NULL,
    chunker_config_hash TEXT NOT NULL,
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    content TEXT NOT NULL,
    search_text TEXT NOT NULL,
    embedding vector(1536),
    section_path TEXT[] NOT NULL DEFAULT ARRAY[]::TEXT[],
    char_start INTEGER NOT NULL CHECK (char_start >= 0),
    char_end INTEGER NOT NULL CHECK (char_end > char_start),
    access_role TEXT NOT NULL CHECK (access_role IN ('public', 'staff')),
    is_current BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT chunks_document_version_acl_fkey
    FOREIGN KEY (document_id, corpus_version, access_role)
        REFERENCES document_versions (document_id, corpus_version, access_role)
        ON DELETE CASCADE,
    UNIQUE (document_id, corpus_version, ordinal)
);

CREATE TABLE IF NOT EXISTS ingestion_embedding_usage (
    ingestion_id BIGSERIAL PRIMARY KEY,
    corpus_version TEXT NOT NULL,
    embedding_model TEXT NOT NULL,
    token_count BIGINT NOT NULL CHECK (token_count >= 0),
    estimated_cost_usd NUMERIC(14, 8) NOT NULL
        CHECK (estimated_cost_usd >= 0),
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

ALTER TABLE chunks
    ADD COLUMN IF NOT EXISTS is_current BOOLEAN NOT NULL DEFAULT TRUE;

ALTER TABLE chunks
    ADD COLUMN IF NOT EXISTS embedding vector(1536);

ALTER TABLE chunks
    DROP CONSTRAINT IF EXISTS chunks_document_id_corpus_version_fkey;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'chunks_document_version_acl_fkey'
          AND conrelid = 'chunks'::regclass
    ) THEN
        ALTER TABLE chunks
            ADD CONSTRAINT chunks_document_version_acl_fkey
            FOREIGN KEY (document_id, corpus_version, access_role)
            REFERENCES document_versions (document_id, corpus_version, access_role)
            ON DELETE CASCADE;
    END IF;
END
$$;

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

CREATE INDEX IF NOT EXISTS chunks_document_idx
    ON chunks (document_id, corpus_version);

CREATE INDEX IF NOT EXISTS chunks_embedding_hnsw_idx
    ON chunks USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 128)
    WHERE embedding IS NOT NULL AND is_current = TRUE;
