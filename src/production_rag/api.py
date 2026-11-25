from __future__ import annotations

from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from psycopg import OperationalError

from production_rag.database import connect
from production_rag.retriever import BM25Retriever

app = FastAPI(title="FastAPI documentation retrieval baseline")
retriever = BM25Retriever()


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
