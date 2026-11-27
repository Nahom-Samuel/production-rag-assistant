from __future__ import annotations

from threading import Lock
from time import perf_counter
from typing import Any

from production_rag.config import (
    EMBEDDING_MODEL,
    RERANKER_ABSTENTION_TAU,
    RERANKER_CANDIDATE_LIMIT,
)
from production_rag.generation.generator import generate_answer, repair_claims
from production_rag.generation.models import Claim, StructuredAnswer
from production_rag.generation.verifier import verify_answer
from production_rag.openai_client import OpenAIClient, Usage
from production_rag.retriever import HybridRetriever


class RAGService:
    def __init__(
        self,
        retriever: HybridRetriever | None = None,
        client_factory: type[OpenAIClient] = OpenAIClient,
    ) -> None:
        self.retriever = retriever or HybridRetriever()
        self._client_factory = client_factory
        self._client: OpenAIClient | None = None
        self._client_lock = Lock()

    def _get_client(self) -> OpenAIClient:
        with self._client_lock:
            if self._client is None:
                self._client = self._client_factory()
            return self._client

    def close(self) -> None:
        with self._client_lock:
            client = self._client
            self._client = None
        if client is not None:
            client.close()
        self.retriever.close()

    def search_docs(
        self,
        query: str,
        user_role: str = "public",
        limit: int = 5,
    ) -> dict[str, Any]:
        if not query.strip():
            raise ValueError("query must not be blank")
        if user_role not in {"public", "staff"}:
            raise ValueError("user_role must be 'public' or 'staff'")

        client = self._get_client()
        embedding_start = perf_counter()
        embeddings, usage = client.embed_texts([query], model=EMBEDDING_MODEL)
        embedding_ms = (perf_counter() - embedding_start) * 1000
        if len(embeddings) != 1:
            raise ValueError("Expected exactly one query embedding")
        response = self.retriever.search(
            query,
            embeddings[0],
            access_role=user_role,
            candidate_limit=max(RERANKER_CANDIDATE_LIMIT, limit),
            result_limit=limit,
        )
        result = response.as_dict()
        result["trace"]["stages_ms"]["query_embedding"] = round(embedding_ms, 3)
        result["trace"]["query_embedding_tokens"] = usage.prompt_tokens
        result["trace"]["query_embedding_cost_usd"] = round(
            usage.embedding_cost_usd,
            8,
        )
        return result

    def answer(self, question: str, user_role: str = "public") -> dict[str, Any]:
        if not question.strip():
            raise ValueError("question must not be blank")
        if user_role not in {"public", "staff"}:
            raise ValueError("user_role must be 'public' or 'staff'")

        total_start = perf_counter()
        client = self._get_client()
        embedding_start = perf_counter()
        embeddings, embedding_usage = client.embed_texts(
            [question],
            model=EMBEDDING_MODEL,
        )
        embedding_ms = (perf_counter() - embedding_start) * 1000
        if len(embeddings) != 1:
            raise ValueError("Expected exactly one query embedding")

        retrieval = self.retriever.search(
            question,
            embeddings[0],
            access_role=user_role,
            candidate_limit=RERANKER_CANDIDATE_LIMIT,
            result_limit=5,
        )
        generation_ms = 0.0
        generation_completion = None
        if (
            not retrieval.passages
            or max(passage.score for passage in retrieval.passages)
            < RERANKER_ABSTENTION_TAU
        ):
            answer = StructuredAnswer(
                status="abstained",
                abstention_reason=(
                    "Retrieved evidence did not meet the relevance threshold."
                ),
                claims=[],
            )
        else:
            generation_start = perf_counter()
            answer, generation_completion = generate_answer(
                question,
                retrieval.passages,
                client,
            )
            generation_ms = (perf_counter() - generation_start) * 1000

        repair_usage = Usage()
        repair_ms = 0.0

        def targeted_repair(invalid_claims: list[Claim]) -> list[Claim]:
            nonlocal repair_usage, repair_ms
            repair_start = perf_counter()
            repaired, completion = repair_claims(
                question,
                invalid_claims,
                retrieval.passages,
                client,
            )
            repair_ms = (perf_counter() - repair_start) * 1000
            repair_usage = completion.usage
            return repaired

        verification_start = perf_counter()
        verification = verify_answer(
            answer,
            retrieval.passages,
            repair=targeted_repair if answer.status == "answered" else None,
        )
        verification_ms = max(
            0.0,
            (perf_counter() - verification_start) * 1000 - repair_ms,
        )

        embedding_cost = embedding_usage.embedding_cost_usd
        generation_cost = (
            generation_completion.usage.generation_cost_usd
            if generation_completion is not None
            else 0.0
        )
        repair_cost = repair_usage.generation_cost_usd
        trace = {
            "stages_ms": {
                "query_embedding": round(embedding_ms, 3),
                **retrieval.trace["stages_ms"],
                "generation": round(generation_ms, 3),
                "targeted_repair_generation": round(repair_ms, 3),
                "citation_verification": round(verification_ms, 3),
            },
            "stages_cost_usd": {
                "query_embedding": round(embedding_cost, 8),
                **{stage: 0.0 for stage in retrieval.trace["stages_ms"]},
                "generation": round(generation_cost, 8),
                "targeted_repair_generation": round(repair_cost, 8),
                "citation_verification": 0.0,
            },
            "total_cost_usd": round(
                embedding_cost + generation_cost + repair_cost,
                8,
            ),
            "usage_tokens": {
                "embedding": embedding_usage.prompt_tokens,
                "generation_input": (
                    generation_completion.usage.prompt_tokens
                    if generation_completion is not None
                    else 0
                ),
                "generation_output": (
                    generation_completion.usage.completion_tokens
                    if generation_completion is not None
                    else 0
                ),
                "repair_input": repair_usage.prompt_tokens,
                "repair_output": repair_usage.completion_tokens,
            },
            "verification": verification.trace(),
            "total_ms": round((perf_counter() - total_start) * 1000, 3),
        }
        return {
            "answer": verification.answer.model_dump(),
            "citations": [
                {"chunk_id": claim.chunk_id, "quote": claim.quote}
                for claim in verification.answer.claims
            ],
            "retrieved_passages": retrieval.as_dict()["passages"],
            "trace": trace,
        }


rag_service = RAGService()


def search_docs(
    query: str,
    user_role: str = "public",
    limit: int = 5,
) -> dict[str, Any]:
    return rag_service.search_docs(query, user_role=user_role, limit=limit)


def answer(question: str, user_role: str = "public") -> dict[str, Any]:
    return rag_service.answer(question, user_role=user_role)
