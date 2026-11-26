from __future__ import annotations

import hashlib
import uuid

from production_rag.database import connect, initialize_schema
from production_rag.deleter import hard_delete_document
from production_rag.retriever import (
    BM25Retriever,
    HybridRetriever,
    VectorRetriever,
)


class _FakeReranker:
    model_name = "test-reranker"
    max_length = 512

    def __init__(self, target_chunk_id: str) -> None:
        self.target_chunk_id = target_chunk_id

    def score(self, query, passages):
        return [
            1.0 if passage.chunk_id == self.target_chunk_id else 0.0
            for passage in passages
        ]


def test_hard_delete_removes_document_from_all_retrieval_modes() -> None:
    suffix = uuid.uuid4().hex
    document_id = f"deletion-test-{suffix}"
    chunk_id = f"deletion-chunk-{suffix}"
    corpus_version = f"deletion-version-{suffix}"
    content = f"deletionconsistency sentinel {suffix}"
    query = f"deletionconsistency sentinel {suffix}"
    vector = [0.01] * 1536
    source_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()

    with connect() as connection:
        initialize_schema(connection)
        with connection.transaction():
            connection.execute(
                """
                INSERT INTO documents (
                    document_id, corpus, source_uri, title, source_text,
                    source_sha256, corpus_version, chunker_config_hash,
                    access_role
                ) VALUES (%s, 'manual', %s, %s, %s, %s, %s, 'deletion-test', 'public')
                """,
                (
                    document_id,
                    f"test://{document_id}",
                    "Deletion consistency fixture",
                    content,
                    source_hash,
                    corpus_version,
                ),
            )
            connection.execute(
                """
                INSERT INTO document_versions (
                    document_id, corpus_version, source_text, source_sha256,
                    chunker_config_hash, access_role
                ) VALUES (%s, %s, %s, %s, 'deletion-test', 'public')
                """,
                (document_id, corpus_version, content, source_hash),
            )
            connection.execute(
                """
                INSERT INTO chunks (
                    chunk_id, document_id, corpus_version, chunker_config_hash,
                    ordinal, content, search_text, embedding, char_start,
                    char_end, access_role, is_current
                ) VALUES (%s, %s, %s, 'deletion-test', 0, %s, %s, %s::vector,
                          0, %s, 'public', TRUE)
                """,
                (
                    chunk_id,
                    document_id,
                    corpus_version,
                    content,
                    content,
                    "[" + ",".join(map(str, vector)) + "]",
                    len(content),
                ),
            )

    bm25 = BM25Retriever()
    vector_retriever = VectorRetriever()
    hybrid = HybridRetriever(reranker=_FakeReranker(chunk_id))
    try:
        assert any(p.chunk_id == chunk_id for p in bm25.search(query).passages)
        assert any(
            p.chunk_id == chunk_id
            for p in vector_retriever.search(vector).passages
        )
        hybrid_before_delete = hybrid.search(query, vector).passages
        assert any(p.chunk_id == chunk_id for p in hybrid_before_delete), [
            p.chunk_id for p in hybrid_before_delete
        ]

        assert hard_delete_document(document_id)
        assert not hard_delete_document(document_id)

        assert all(
            passage.doc_id != document_id
            for passage in bm25.search(query).passages
        )
        assert all(
            passage.doc_id != document_id
            for passage in vector_retriever.search(vector).passages
        )
        assert all(
            passage.doc_id != document_id
            for passage in hybrid.search(query, vector).passages
        )
    finally:
        hard_delete_document(document_id)
