from __future__ import annotations

from dataclasses import asdict, dataclass
from time import perf_counter
from typing import Any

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
            Passage(
                chunk_id=row[0],
                doc_id=row[1],
                corpus_version=row[2],
                content=row[3],
                section_path=tuple(row[4]),
                char_start=row[5],
                char_end=row[6],
                access_role=row[7],
                title=row[8],
                score=float(row[9]),
            )
            for row in rows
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
