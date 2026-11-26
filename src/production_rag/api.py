from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator, Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field
from psycopg import OperationalError

from production_rag.database import close_pool, connect
from production_rag.service import rag_service


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    rag_service.retriever.warmup()
    try:
        yield
    finally:
        rag_service.close()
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
        return rag_service.search_docs(query, access_role, limit)
    except OperationalError as error:
        raise HTTPException(status_code=503, detail="Search database unavailable") from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post("/query")
def query(request: QueryRequest) -> dict[str, object]:
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="question must not be blank")
    try:
        return rag_service.answer(request.question, request.user_role)
    except OperationalError as error:
        raise HTTPException(status_code=503, detail="Query database unavailable") from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error
