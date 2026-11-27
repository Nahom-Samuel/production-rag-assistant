from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator, Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from psycopg import OperationalError
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from production_rag.config import QUERY_RATE_LIMIT
from production_rag.database import close_pool, connect
from production_rag.service import rag_service


def _client_ip(request: Request) -> str:
    forwarded_for = request.headers.get("x-forwarded-for", "")
    if forwarded_for:
        forwarded_ip = forwarded_for.split(",", maxsplit=1)[0].strip()
        if forwarded_ip:
            return forwarded_ip
    return get_remote_address(request)


def _is_pytest_running() -> bool:
    return "PYTEST_CURRENT_TEST" in os.environ


limiter = Limiter(key_func=_client_ip)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    rag_service.retriever.warmup()
    try:
        yield
    finally:
        rag_service.close()
        close_pool()


app = FastAPI(
    title="PostHog public knowledge-base demo",
    lifespan=lifespan,
)
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def rate_limit_exceeded(
    request: Request,
    error: RateLimitExceeded,
) -> JSONResponse:
    del request, error
    return JSONResponse(
        status_code=429,
        content={
            "detail": "You’ve reached the demo request limit. Please try again later."
        },
    )


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=1)
    user_role: Literal["public", "staff"] = "public"


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def home() -> HTMLResponse:
    html_path = Path(__file__).parent / "static" / "index.html"
    return HTMLResponse(html_path.read_text(encoding="utf-8"))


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


def query(request: QueryRequest) -> dict[str, object]:
    if not request.question.strip():
        raise HTTPException(status_code=422, detail="question must not be blank")
    try:
        return rag_service.answer(request.question, request.user_role)
    except OperationalError as error:
        raise HTTPException(status_code=503, detail="Query database unavailable") from error
    except RuntimeError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@app.post("/query")
@limiter.limit(QUERY_RATE_LIMIT, exempt_when=lambda: _is_pytest_running())
def rate_limited_query(
    request: Request,
    payload: QueryRequest,
) -> dict[str, object]:
    return query(payload)
