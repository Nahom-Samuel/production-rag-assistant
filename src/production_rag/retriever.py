from __future__ import annotations

import math
from dataclasses import asdict, dataclass, replace
from time import perf_counter
from typing import Any

from production_rag.config import (
    EMBEDDING_DIMENSIONS,
    HNSW_EF_SEARCH,
    HNSW_MAX_SCAN_TUPLES,
    RERANKER_MODEL,
)
from production_rag.database import connect

_ROLE_SCOPE = {
    "public": ("public",),
    "staff": ("public", "staff"),
}


@dataclass(frozen=True)
class Passage:
    chunk_id: str
    doc_id: str
    corpus_version: str
    content: str
    section_path: tuple[str, ...]
    char_start: int
    char_end: int
    access_role: str
    title: str
    source_type: str
    score: float


@dataclass(frozen=True)
class SearchResponse:
    passages: tuple[Passage, ...]
    trace: dict[str, Any]

    def as_dict(self) -> dict[str, Any]:
        return {
            "passages": [
                {**asdict(passage), "section_path": list(passage.section_path)}
                for passage in self.passages
            ],
            "trace": self.trace,
        }


class BM25Retriever:
    def search(
        self,
        query: str,
        access_role: str = "public",
        limit: int = 5,
    ) -> SearchResponse:
        if access_role not in _ROLE_SCOPE:
            raise ValueError("access_role must be 'public' or 'staff'")
        if not query.strip():
            raise ValueError("query must not be empty")
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")

        total_start = perf_counter()
        connect_start = perf_counter()
        with connect() as connection:
            connect_ms = (perf_counter() - connect_start) * 1000
            roles = _ROLE_SCOPE[access_role]
            role_placeholders = ", ".join(["%s"] * len(roles))
            statement = f"""
                SELECT
                    c.chunk_id,
                    c.document_id AS doc_id,
                    c.corpus_version,
                    c.content,
                    c.section_path,
                    c.char_start,
                    c.char_end,
                    c.access_role,
                    d.title,
                    d.corpus AS source_type,
                    pdb.score(c.chunk_id) AS score
                FROM chunks AS c
                JOIN documents AS d
                    ON d.document_id = c.document_id
                    AND d.corpus_version = c.corpus_version
                WHERE c.search_text ||| %s
                    AND c.access_role IN ({role_placeholders})
                    AND c.is_current = TRUE
                ORDER BY pdb.score(c.chunk_id) DESC, c.chunk_id
                LIMIT %s
            """
            query_start = perf_counter()
            rows = connection.execute(
                statement,
                (query, *roles, limit),
            ).fetchall()
            query_ms = (perf_counter() - query_start) * 1000

        passages = tuple(
            _passage_from_row(row) for row in rows
        )
        return SearchResponse(
            passages=passages,
            trace={
                "stages_ms": {
                    "database_connect": round(connect_ms, 3),
                    "bm25_index_query": round(query_ms, 3),
                },
                "total_ms": round((perf_counter() - total_start) * 1000, 3),
            },
        )


def _passage_from_row(row: tuple[Any, ...]) -> Passage:
    return Passage(
        chunk_id=row[0],
        doc_id=row[1],
        corpus_version=row[2],
        content=row[3],
        section_path=tuple(row[4]),
        char_start=row[5],
        char_end=row[6],
        access_role=row[7],
        title=row[8],
        source_type=row[9],
        score=float(row[10]),
    )


class VectorRetriever:
    def search(
        self,
        query_embedding: list[float],
        access_role: str = "public",
        limit: int = 5,
    ) -> SearchResponse:
        if access_role not in _ROLE_SCOPE:
            raise ValueError("access_role must be 'public' or 'staff'")
        if not query_embedding:
            raise ValueError("query_embedding must not be empty")
        if len(query_embedding) != EMBEDDING_DIMENSIONS:
            raise ValueError(
                f"query_embedding must have {EMBEDDING_DIMENSIONS} dimensions"
            )
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")

        total_start = perf_counter()
        connect_start = perf_counter()
        with connect() as connection:
            connect_ms = (perf_counter() - connect_start) * 1000
            roles = _ROLE_SCOPE[access_role]
            role_placeholders = ", ".join(["%s"] * len(roles))
            query_start = perf_counter()
            connection.execute(
                "SELECT set_config('hnsw.iterative_scan', 'strict_order', true)"
            )
            connection.execute(
                "SELECT set_config('hnsw.ef_search', %s, true)",
                (str(HNSW_EF_SEARCH),),
            )
            connection.execute(
                "SELECT set_config('hnsw.max_scan_tuples', %s, true)",
                (str(HNSW_MAX_SCAN_TUPLES),),
            )
            vector = "[" + ",".join(str(value) for value in query_embedding) + "]"
            rows = connection.execute(
                f"""
                SELECT
                    c.chunk_id,
                    c.document_id AS doc_id,
                    c.corpus_version,
                    c.content,
                    c.section_path,
                    c.char_start,
                    c.char_end,
                    c.access_role,
                    d.title,
                    d.corpus AS source_type,
                    1 - (c.embedding <=> %s::vector) AS score
                FROM chunks AS c
                JOIN documents AS d
                    ON d.document_id = c.document_id
                    AND d.corpus_version = c.corpus_version
                WHERE c.embedding IS NOT NULL
                    AND c.access_role IN ({role_placeholders})
                    AND c.is_current = TRUE
                ORDER BY c.embedding <=> %s::vector, c.chunk_id
                LIMIT %s
                """,
                (vector, *roles, vector, limit),
            ).fetchall()
            query_ms = (perf_counter() - query_start) * 1000

        return SearchResponse(
            passages=tuple(_passage_from_row(row) for row in rows),
            trace={
                "stages_ms": {
                    "database_connect": round(connect_ms, 3),
                    "vector_index_query": round(query_ms, 3),
                },
                "total_ms": round((perf_counter() - total_start) * 1000, 3),
                "filtered_ann": {
                    "iterative_scan": "strict_order",
                    "ef_search": HNSW_EF_SEARCH,
                    "max_scan_tuples": HNSW_MAX_SCAN_TUPLES,
                    "access_role_predicate_in_query": True,
                },
            },
        )


class CrossEncoderReranker:
    def __init__(self, model: Any | None = None) -> None:
        self._model = model

    def _load_model(self) -> Any:
        if self._model is None:
            try:
                from sentence_transformers import CrossEncoder
                from torch.nn import Identity
            except ImportError as error:
                raise RuntimeError(
                    "Install the project dependencies to use the cross-encoder "
                    "reranker"
                ) from error
            self._model = CrossEncoder(
                RERANKER_MODEL,
                activation_fn=Identity(),
            )
        return self._model

    def warmup(self) -> None:
        self._load_model()

    def score(self, query: str, passages: tuple[Passage, ...]) -> list[float]:
        if not passages:
            return []
        raw_scores = self._load_model().predict(
            [(query, passage.content) for passage in passages]
        )
        if hasattr(raw_scores, "tolist"):
            raw_scores = raw_scores.tolist()
        if not isinstance(raw_scores, (list, tuple)):
            raw_scores = [raw_scores]
        if len(raw_scores) != len(passages):
            raise ValueError("Reranker score count does not match passage count")
        probabilities: list[float] = []
        for raw_score in raw_scores:
            if isinstance(raw_score, (list, tuple)):
                if len(raw_score) != 1:
                    raise ValueError("Reranker must return one score per passage")
                raw_score = raw_score[0]
            logit = float(raw_score)
            probability = (
                1.0 / (1.0 + math.exp(-logit))
                if logit >= 0
                else math.exp(logit) / (1.0 + math.exp(logit))
            )
            probabilities.append(probability)
        return probabilities


class HybridRetriever:
    def __init__(
        self,
        bm25: BM25Retriever | None = None,
        vector: VectorRetriever | None = None,
        reranker: CrossEncoderReranker | None = None,
        rrf_constant: int = 60,
    ) -> None:
        if rrf_constant < 1:
            raise ValueError("rrf_constant must be positive")
        self.bm25 = bm25 or BM25Retriever()
        self.vector = vector or VectorRetriever()
        self.reranker = reranker or CrossEncoderReranker()
        self.rrf_constant = rrf_constant

    def warmup(self) -> None:
        self.reranker.warmup()

    def search(
        self,
        query: str,
        query_embedding: list[float],
        access_role: str = "public",
        candidate_limit: int = 20,
        result_limit: int = 5,
    ) -> SearchResponse:
        if not 1 <= candidate_limit <= 100:
            raise ValueError("candidate_limit must be between 1 and 100")
        if not 1 <= result_limit <= candidate_limit:
            raise ValueError("result_limit must be between 1 and candidate_limit")

        total_start = perf_counter()
        bm25_response = self.bm25.search(
            query, access_role=access_role, limit=candidate_limit
        )
        vector_response = self.vector.search(
            query_embedding, access_role=access_role, limit=candidate_limit
        )
        fusion_start = perf_counter()
        by_chunk_id: dict[str, Passage] = {}
        fused_scores: dict[str, float] = {}
        for response in (bm25_response, vector_response):
            for rank, passage in enumerate(response.passages, start=1):
                by_chunk_id.setdefault(passage.chunk_id, passage)
                fused_scores[passage.chunk_id] = (
                    fused_scores.get(passage.chunk_id, 0.0)
                    + 1.0 / (self.rrf_constant + rank)
                )
        candidates = sorted(
            by_chunk_id.values(),
            key=lambda passage: (-fused_scores[passage.chunk_id], passage.chunk_id),
        )[:candidate_limit]
        fusion_ms = (perf_counter() - fusion_start) * 1000
        rerank_start = perf_counter()
        candidate_tuple = tuple(candidates)
        probabilities = self.reranker.score(query, candidate_tuple)
        ranked = sorted(
            zip(candidate_tuple, probabilities, strict=True),
            key=lambda item: (-item[1], item[0].chunk_id),
        )[:result_limit]
        rerank_ms = (perf_counter() - rerank_start) * 1000
        passages = tuple(
            replace(passage, score=probability)
            for passage, probability in ranked
        )
        stages_ms = {
            "bm25_database_connect": bm25_response.trace["stages_ms"].get(
                "database_connect",
                0.0,
            ),
            "bm25_index_query": bm25_response.trace["stages_ms"][
                "bm25_index_query"
            ],
            "vector_database_connect": vector_response.trace["stages_ms"].get(
                "database_connect",
                0.0,
            ),
            "vector_index_query": vector_response.trace["stages_ms"][
                "vector_index_query"
            ],
            "rrf_fusion": round(fusion_ms, 3),
            "cross_encoder_rerank": round(rerank_ms, 3),
        }
        return SearchResponse(
            passages=passages,
            trace={
                "stages_ms": stages_ms,
                "total_ms": round((perf_counter() - total_start) * 1000, 3),
                "rrf": {
                    "candidate_limit": candidate_limit,
                    "candidate_count": len(candidates),
                    "rrf_constant": self.rrf_constant,
                    "prefiltered_access_role": access_role,
                },
                "reranker": {
                    "model": RERANKER_MODEL,
                    "score_type": "sigmoid_probability",
                    "scored_count": len(candidate_tuple),
                },
            },
        )
