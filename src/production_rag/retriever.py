from __future__ import annotations

import math
from dataclasses import asdict, dataclass, replace
from threading import Lock
from time import perf_counter
from typing import Any, Protocol

import httpx

from production_rag.config import (
    COHERE_API_KEY,
    COHERE_RERANK_MODEL,
    EMBEDDING_DIMENSIONS,
    HNSW_EF_SEARCH,
    HNSW_MAX_SCAN_TUPLES,
    LEXICAL_BACKEND,
    RERANKER_CANDIDATE_LIMIT,
    RERANKER_BACKEND,
    RERANKER_MAX_LENGTH,
    RERANKER_MODEL,
)
from production_rag.database import connect

_ROLE_SCOPE = {
    "public": ("public",),
    "staff": ("public", "staff"),
}
_CROSS_ENCODER_MODELS: dict[str, Any] = {}
_WARMED_CROSS_ENCODERS: set[tuple[str, int, int]] = set()
_CROSS_ENCODER_LOCK = Lock()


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
    source_uri: str = ""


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


class Reranker(Protocol):
    model_name: str
    max_length: int | None
    score_type: str

    def warmup(self) -> None: ...

    def score(self, query: str, passages: tuple[Passage, ...]) -> list[float]: ...

    def close(self) -> None: ...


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
            if LEXICAL_BACKEND == "paradedb":
                lexical_join = ""
                lexical_predicate = "c.search_text ||| %s"
                score_expression = "pdb.score(c.chunk_id)"
                lexical_parameters = (query,)
            else:
                lexical_join = (
                    "CROSS JOIN LATERAL ("
                    "SELECT plainto_tsquery('english', %s) AS query"
                    ") AS lexical_query"
                )
                lexical_predicate = "c.search_vector @@ lexical_query.query"
                score_expression = (
                    "ts_rank_cd(c.search_vector, lexical_query.query)"
                )
                lexical_parameters = (query,)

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
                    {score_expression} AS score,
                    d.source_uri
                FROM chunks AS c
                JOIN documents AS d
                    ON d.document_id = c.document_id
                    AND d.corpus_version = c.corpus_version
                {lexical_join}
                WHERE {lexical_predicate}
                    AND c.access_role IN ({role_placeholders})
                    AND c.is_current = TRUE
                ORDER BY score DESC, c.chunk_id
                LIMIT %s
            """
            query_start = perf_counter()
            rows = connection.execute(
                statement,
                (*lexical_parameters, *roles, limit),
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
        source_uri=row[11] if len(row) > 11 else "",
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
                    1 - (c.embedding <=> %s::vector) AS score,
                    d.source_uri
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
    score_type = "sigmoid_probability"

    def __init__(
        self,
        model: Any | None = None,
        model_name: str = RERANKER_MODEL,
        max_length: int = RERANKER_MAX_LENGTH,
    ) -> None:
        if not 1 <= max_length <= 512:
            raise ValueError("max_length must be between 1 and 512")
        self._model = model
        self._injected_model = model is not None
        self.model_name = model_name
        self.max_length = max_length

    def _load_model(self) -> Any:
        if self._model is None:
            with _CROSS_ENCODER_LOCK:
                if self.model_name not in _CROSS_ENCODER_MODELS:
                    try:
                        from sentence_transformers import CrossEncoder
                        from torch.nn import Identity
                    except ImportError as error:
                        raise RuntimeError(
                            "Install the project dependencies to use the "
                            "cross-encoder reranker"
                        ) from error
                    _CROSS_ENCODER_MODELS[self.model_name] = CrossEncoder(
                        self.model_name,
                        activation_fn=Identity(),
                        max_length=self.max_length,
                    )
                self._model = _CROSS_ENCODER_MODELS[self.model_name]
        return self._model

    def warmup(self) -> None:
        model = self._load_model()
        key = (
            self.model_name,
            self.max_length,
            id(model) if self._injected_model else 0,
        )
        with _CROSS_ENCODER_LOCK:
            if key not in _WARMED_CROSS_ENCODERS:
                model.max_length = self.max_length
                model.predict(
                    [("warmup query", "warmup passage")],
                    show_progress_bar=False,
                )
                _WARMED_CROSS_ENCODERS.add(key)

    def score(self, query: str, passages: tuple[Passage, ...]) -> list[float]:
        if not passages:
            return []
        model = self._load_model()
        with _CROSS_ENCODER_LOCK:
            model.max_length = self.max_length
            raw_scores = model.predict(
                [(query, passage.content) for passage in passages],
                show_progress_bar=False,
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

    def close(self) -> None:
        return None


class CohereReranker:
    score_type = "relevance_score"
    max_length = None

    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
        client: httpx.Client | None = None,
    ) -> None:
        resolved_api_key = COHERE_API_KEY if api_key is None else api_key
        if not resolved_api_key:
            raise RuntimeError(
                "COHERE_API_KEY is required when RERANKER_BACKEND=cohere"
            )
        self.model_name = (
            COHERE_RERANK_MODEL if model_name is None else model_name
        )
        self._client = client or httpx.Client(
            headers={"Authorization": f"Bearer {resolved_api_key}"},
            timeout=30.0,
        )

    def warmup(self) -> None:
        return None

    def score(self, query: str, passages: tuple[Passage, ...]) -> list[float]:
        if not passages:
            return []
        response = self._client.post(
            "https://api.cohere.com/v2/rerank",
            json={
                "model": self.model_name,
                "query": query,
                "documents": [passage.content for passage in passages],
                "top_n": len(passages),
            },
        )
        response.raise_for_status()
        payload = response.json()
        results = payload.get("results") if isinstance(payload, dict) else None
        if not isinstance(results, list):
            raise ValueError("Invalid Cohere rerank response: missing results")

        scores: list[float | None] = [None] * len(passages)
        for result in results:
            if not isinstance(result, dict):
                raise ValueError("Invalid Cohere rerank result")
            index = result.get("index")
            relevance_score = result.get("relevance_score")
            if (
                not isinstance(index, int)
                or isinstance(index, bool)
                or not 0 <= index < len(passages)
                or scores[index] is not None
            ):
                raise ValueError("Invalid Cohere rerank result index")
            score = float(relevance_score)
            if not 0.0 <= score <= 1.0:
                raise ValueError("Cohere relevance_score must be between 0 and 1")
            scores[index] = score
        if any(score is None for score in scores):
            raise ValueError("Cohere returned an incomplete set of rerank scores")
        return [score for score in scores if score is not None]

    def close(self) -> None:
        self._client.close()


def _create_reranker() -> Reranker:
    if RERANKER_BACKEND == "cohere":
        return CohereReranker()
    return CrossEncoderReranker()


class HybridRetriever:
    def __init__(
        self,
        bm25: BM25Retriever | None = None,
        vector: VectorRetriever | None = None,
        reranker: Reranker | None = None,
        rrf_constant: int = 60,
        candidate_limit: int = RERANKER_CANDIDATE_LIMIT,
    ) -> None:
        if rrf_constant < 1:
            raise ValueError("rrf_constant must be positive")
        if not 5 <= candidate_limit <= 100:
            raise ValueError("candidate_limit must be between 5 and 100")
        self.bm25 = bm25 or BM25Retriever()
        self.vector = vector or VectorRetriever()
        self.reranker = reranker or _create_reranker()
        self.rrf_constant = rrf_constant
        self.candidate_limit = candidate_limit

    def warmup(self) -> None:
        self.reranker.warmup()

    def close(self) -> None:
        close = getattr(self.reranker, "close", None)
        if close is not None:
            close()

    def search(
        self,
        query: str,
        query_embedding: list[float],
        access_role: str = "public",
        candidate_limit: int | None = None,
        result_limit: int = 5,
    ) -> SearchResponse:
        if candidate_limit is None:
            candidate_limit = self.candidate_limit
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
                    "model": self.reranker.model_name,
                    "score_type": getattr(
                        self.reranker,
                        "score_type",
                        "sigmoid_probability",
                    ),
                    "max_length": self.reranker.max_length,
                    "scored_count": len(candidate_tuple),
                },
            },
        )
