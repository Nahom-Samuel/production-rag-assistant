from __future__ import annotations

from contextlib import asynccontextmanager
from time import perf_counter
from typing import AsyncGenerator, Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from psycopg import OperationalError

from production_rag.config import (
    EMBEDDING_MODEL,
    RERANKER_CANDIDATE_LIMIT,
    RERANKER_ABSTENTION_TAU,
)
from production_rag.database import close_pool, connect
from production_rag.generation.generator import generate_answer, repair_claims
from production_rag.generation.models import Claim, StructuredAnswer
from production_rag.generation.verifier import verify_answer
from production_rag.openai_client import OpenAIClient, Usage
from production_rag.retriever import HybridRetriever

retriever = HybridRetriever()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    retriever.warmup()
    try:
        yield
    finally:
        close_pool()


app = FastAPI(
    title="FastAPI documentation retrieval baseline",
    lifespan=lifespan,
)


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1)
    user_role: Literal["public", "staff"] = "public"


@app.get("/health")
def health() -> dict[str, str]:
    try:
        with connect() as connection:
            connection.execute("SELECT 1")
    except OperationalError as error:
        raise HTTPException(status_code=503, detail="Database unavailable") from error
    return {"status": "ok"}


@app.get("/search")
def search(
    query: str = Query(min_length=1),
    access_role: Literal["public", "staff"] = "public",
    limit: int = Query(default=5, ge=1, le=100),
) -> dict[str, object]:
    if not query.strip():
        raise HTTPException(status_code=422, detail="query must not be blank")
    try:
        return retriever.search(query, access_role, limit).as_dict()
    except OperationalError as error:
        raise HTTPException(status_code=503, detail="Search database unavailable") from error


@app.post("/query")
def query(request: QueryRequest) -> dict[str, object]:
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="question must not be blank")

    total_start = perf_counter()
    try:
        client = OpenAIClient()
        embedding_start = perf_counter()
        embeddings, embedding_usage = client.embed_texts(
            [request.question],
            model=EMBEDDING_MODEL,
        )
        embedding_ms = (perf_counter() - embedding_start) * 1000
        if len(embeddings) != 1:
            raise ValueError("Expected exactly one query embedding")

        retrieval = retriever.search(
            request.question,
            embeddings[0],
            access_role=request.user_role,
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
                abstention_reason="Retrieved evidence did not meet the relevance threshold.",
                claims=[],
            )
        else:
            generation_start = perf_counter()
            answer, generation_completion = generate_answer(
                request.question,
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
                request.question,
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
    except OperationalError as error:
        raise HTTPException(status_code=503, detail="Query database unavailable") from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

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
            claim.model_dump() for claim in verification.answer.claims
        ],
        "retrieved_passages": retrieval.as_dict()["passages"],
        "trace": trace,
    }
